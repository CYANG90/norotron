#!/usr/bin/env python3
"""Fail-closed VRAM swap: local LLM host <-> ComfyUI render.

One GPU, two tenants. A local model host (Strata-style API) and ComfyUI
cannot both hold a 16 GB card, so a render swaps tenants in order:

    unload LLM -> verify VRAM free -> submit render -> wait
    -> free ComfyUI -> reload LLM -> verify loaded

Design rules, learned the hard way:
- Fail closed. If unload is not *confirmed* (health says unloaded AND
  free VRAM clears the threshold), abort before submitting the render.
  Rendering into a full card does not fail fast; it grinds for tens of
  minutes. Never continue on a warning.
- Verify, do not fire-and-forget. Reload is polled until the host
  reports the model loaded again. A reload failure is reported, never
  masked, and never replaces the render's own error.
- Loopback only. Both services must be on 127.0.0.1 / localhost.
  Anything else is refused before a single request is sent.
- Secrets stay in the environment. The host API key is read from
  STRATA_API_KEY (or --api-key-env NAME) and is never printed or logged.
- The host port is dynamic. Discovery probes a small loopback range
  for a /health payload naming the service; --strata-url pins it.

Verified against a Strata-style host: GET /health is public and reports
{"service": "strata", "loaded": bool, "model": ...}; POST /unload and
POST /load take an empty JSON body and a Bearer API key. ComfyUI:
POST /prompt, GET /history/<id>, POST /free.

Clean-room reference code. No personal data, paths, or credentials.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


class SwapError(RuntimeError):
    """Any swap step failed; the message says which and why."""


def require_loopback(url: str, label: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or parsed.hostname not in LOOPBACK_HOSTS:
        raise SwapError(f"{label} must be a loopback http(s) URL, got: {url!r}")
    return url.rstrip("/")


@dataclass
class Config:
    comfy_url: str = "http://127.0.0.1:8188"
    strata_url: str | None = None  # None = discover on loopback
    strata_ports: range = field(default_factory=lambda: range(18500, 18511))
    api_key_env: str = "STRATA_API_KEY"
    # Optional host run-config JSON holding the key (read in memory only,
    # never printed). Env var wins when both are set.
    strata_config: str | None = None
    min_free_vram_mib: int = 12500
    vram_timeout_sec: float = 60.0
    job_timeout_sec: float = 900.0
    reload_timeout_sec: float = 300.0
    poll_interval_sec: float = 2.0
    reload: bool = True

    def api_key(self) -> str | None:
        key = os.environ.get(self.api_key_env, "").strip()
        if key:
            return key
        if self.strata_config:
            try:
                data = json.loads(
                    Path(self.strata_config).read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return None
            if isinstance(data, dict):
                for field_name in ("api_key", "apiKey"):
                    value = data.get(field_name)
                    if isinstance(value, str) and value.strip():
                        return value.strip()
        return None


def http_json(
    url: str,
    data: dict | None = None,
    *,
    key: str | None = None,
    timeout: float = 30.0,
) -> dict:
    body = json.dumps(data).encode("utf-8") if data is not None else None
    headers = {"Content-Type": "application/json"} if body else {}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(
        url, data=body, headers=headers,
        method="POST" if body is not None else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        # Status only. Error bodies can echo request details; never log them.
        raise SwapError(f"{url} returned HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise SwapError(f"{url} unreachable: {exc.reason if hasattr(exc, 'reason') else exc}") from exc
    if not raw.strip():
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SwapError(f"{url} returned non-JSON") from exc
    if not isinstance(parsed, dict):
        raise SwapError(f"{url} returned JSON that is not an object")
    return parsed


def free_vram_mib(gpu_index: int = 0) -> int:
    """Free GPU memory in MiB via nvidia-smi (no shell)."""
    try:
        out = subprocess.run(
            ["nvidia-smi", f"--id={gpu_index}",
             "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=15, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SwapError(f"nvidia-smi unavailable: {exc}") from exc
    if out.returncode != 0:
        raise SwapError(f"nvidia-smi failed (exit {out.returncode})")
    try:
        return int(out.stdout.strip().splitlines()[0])
    except (IndexError, ValueError) as exc:
        raise SwapError(f"unparsable nvidia-smi output: {out.stdout!r}") from exc


class VramSwap:
    """Swap orchestrator. HTTP and VRAM probes are injectable for tests."""

    def __init__(
        self,
        config: Config | None = None,
        *,
        http: Callable[..., dict] = http_json,
        vram: Callable[[], int] = free_vram_mib,
        sleep: Callable[[float], None] = time.sleep,
        log: Callable[[str], None] = print,
    ) -> None:
        self.cfg = config or Config()
        self.cfg.comfy_url = require_loopback(self.cfg.comfy_url, "comfy_url")
        if self.cfg.strata_url:
            self.cfg.strata_url = require_loopback(self.cfg.strata_url, "strata_url")
        self.http = http
        self.vram = vram
        self.sleep = sleep
        self.log = log
        self._strata_url: str | None = self.cfg.strata_url

    # -- host discovery / state -------------------------------------------
    def strata_url(self) -> str:
        if self._strata_url:
            return self._strata_url
        for port in self.cfg.strata_ports:
            url = f"http://127.0.0.1:{port}"
            try:
                health = self.http(f"{url}/health", timeout=3.0)
            except SwapError:
                continue
            if health.get("service") == "strata":
                self._strata_url = url
                self.log(f"[*] Model host discovered at {url}")
                return url
        raise SwapError(
            "model host not found on loopback ports "
            f"{self.cfg.strata_ports.start}-{self.cfg.strata_ports.stop - 1}; "
            "is it running? Pin it with --strata-url."
        )

    def host_health(self) -> dict:
        return self.http(f"{self.strata_url()}/health", timeout=10.0)

    def wait_until(self, predicate: Callable[[], bool], timeout: float,
                   what: str) -> None:
        deadline = time.monotonic() + timeout
        while True:
            if predicate():
                return
            if time.monotonic() >= deadline:
                raise SwapError(f"timed out after {timeout:.0f}s waiting for {what}")
            self.sleep(min(self.cfg.poll_interval_sec, 1.0))

    def wait_for_vram(self) -> int:
        last: list[int] = []

        def enough() -> bool:
            last.append(self.vram())
            return last[-1] >= self.cfg.min_free_vram_mib

        try:
            self.wait_until(enough, self.cfg.vram_timeout_sec,
                            f"{self.cfg.min_free_vram_mib} MiB free VRAM")
        except SwapError as exc:
            seen = last[-1] if last else -1
            raise SwapError(f"{exc} (last seen: {seen} MiB free)") from exc
        return last[-1]

    # -- swap steps ---------------------------------------------------------
    def unload_host(self) -> None:
        """Unload the LLM and confirm it. Fail closed on any doubt."""
        health = self.host_health()
        if health.get("loaded") is False:
            self.log("[1/5] Model host already unloaded.")
        else:
            self.log("[1/5] Unloading model host...")
            # Auth failure here is fatal, not a warning: continuing would
            # submit a render into a full card.
            self.http(f"{self.strata_url()}/unload", {},
                      key=self.cfg.api_key(), timeout=60.0)
            self.wait_until(
                lambda: self.host_health().get("loaded") is False,
                self.cfg.vram_timeout_sec, "host to report unloaded")
        free = self.wait_for_vram()
        self.log(f"      VRAM cleared: {free} MiB free")

    def submit_workflow(self, workflow: dict) -> str:
        if not isinstance(workflow, dict) or not workflow:
            raise SwapError("workflow must be a non-empty JSON object")
        payload = workflow if "prompt" in workflow else {"prompt": workflow}
        payload = {**payload, "client_id": payload.get("client_id") or uuid.uuid4().hex}
        self.log("[2/5] Submitting ComfyUI workflow...")
        res = self.http(f"{self.cfg.comfy_url}/prompt", payload, timeout=30.0)
        prompt_id = res.get("prompt_id")
        if not prompt_id:
            raise SwapError("ComfyUI did not return a prompt_id")
        self.log(f"      Queued prompt_id={prompt_id}")
        return str(prompt_id)

    def wait_for_job(self, prompt_id: str) -> dict:
        self.log("[3/5] Waiting for render...")
        result: dict = {}

        def done() -> bool:
            history = self.http(
                f"{self.cfg.comfy_url}/history/{prompt_id}", timeout=15.0)
            entry = history.get(prompt_id)
            if not entry:
                return False
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                raise SwapError(f"ComfyUI execution failed: {status}")
            if status.get("completed") is False and not entry.get("outputs"):
                return False
            result.update(entry)
            return True

        self.wait_until(done, self.cfg.job_timeout_sec, "render to complete")
        self.log("      Render finished.")
        return result

    def free_comfy(self) -> None:
        self.log("[4/5] Freeing ComfyUI models...")
        self.http(f"{self.cfg.comfy_url}/free",
                  {"unload_models": True, "free_memory": True}, timeout=60.0)
        free = self.wait_for_vram()
        self.log(f"      VRAM cleared: {free} MiB free")

    def reload_host(self) -> None:
        self.log("[5/5] Reloading model host...")
        self.http(f"{self.strata_url()}/load", {},
                  key=self.cfg.api_key(), timeout=60.0)
        self.wait_until(
            lambda: self.host_health().get("loaded") is True,
            self.cfg.reload_timeout_sec, "host to report loaded")
        self.log("      Model host loaded and verified.")

    def run(self, workflow: dict) -> dict:
        """Full swap. The host is restored even if the render fails."""
        self.unload_host()  # fail-closed: raises before any render starts
        render_error: SwapError | None = None
        entry: dict = {}
        try:
            entry = self.wait_for_job(self.submit_workflow(workflow))
        except SwapError as exc:
            render_error = exc
        finally:
            restore_errors: list[str] = []
            try:
                self.free_comfy()
            except SwapError as exc:
                restore_errors.append(f"free ComfyUI: {exc}")
            if self.cfg.reload:
                try:
                    self.reload_host()
                except SwapError as exc:
                    restore_errors.append(f"reload host: {exc}")
            if restore_errors:
                msg = "; ".join(restore_errors)
                if render_error is not None:
                    raise SwapError(
                        f"render failed ({render_error}); restore also "
                        f"failed: {msg}") from render_error
                raise SwapError(f"render ok but restore failed: {msg}")
        if render_error is not None:
            raise render_error
        return entry


def load_workflow(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SwapError(f"cannot read workflow {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise SwapError(f"workflow {path} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise SwapError(f"workflow {path} must contain a JSON object")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Swap VRAM from the local model host to a ComfyUI render, then back.")
    parser.add_argument("workflow", type=Path, help="ComfyUI API-format workflow JSON")
    parser.add_argument("--comfy-url", default=Config.comfy_url)
    parser.add_argument("--strata-url", default=None,
                        help="pin the model host URL (default: discover on loopback)")
    parser.add_argument("--api-key-env", default="STRATA_API_KEY",
                        help="env var holding the host API key (never printed)")
    parser.add_argument("--strata-config", default=None,
                        help="host run-config JSON to read the key from (in memory only)")
    parser.add_argument("--min-free-vram-mib", type=int, default=12500)
    parser.add_argument("--job-timeout-sec", type=float, default=900.0)
    parser.add_argument("--no-reload", action="store_true",
                        help="leave the model host unloaded after the render")
    parser.add_argument("--dry-run", action="store_true",
                        help="discover host + report state/VRAM, change nothing")
    args = parser.parse_args(argv)

    cfg = Config(
        comfy_url=args.comfy_url,
        strata_url=args.strata_url,
        api_key_env=args.api_key_env,
        strata_config=args.strata_config,
        min_free_vram_mib=args.min_free_vram_mib,
        job_timeout_sec=args.job_timeout_sec,
        reload=not args.no_reload,
    )
    try:
        swap = VramSwap(cfg)
        if args.dry_run:
            health = swap.host_health()
            print(f"host: {swap.strata_url()} loaded={health.get('loaded')} "
                  f"model={health.get('model')}")
            print(f"free VRAM: {swap.vram()} MiB "
                  f"(threshold {cfg.min_free_vram_mib} MiB)")
            print(f"api key env {cfg.api_key_env}: "
                  f"{'set' if cfg.api_key() else 'NOT set'}")
            return 0
        swap.run(load_workflow(args.workflow))
    except SwapError as exc:
        print(f"[!] FAIL-CLOSED: {exc}", file=sys.stderr)
        return 1
    print("[+] Swap render complete, model host restored.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
