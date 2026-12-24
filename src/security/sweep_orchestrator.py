"""Fail-closed sweep orchestrator, clean-room reference.

Chains collect/prefilter -> optional LLM sub-agents -> report using
subprocess.run(..., shell=False). Fails closed when the HMAC key is
missing or baseline verification fails. Skips LLM sub-agents when the
pre-filter finds zero anomalies. Key material is loaded by the owner
from an OS vault (e.g. Windows DPAPI / Credential Manager) outside the
workspace and passed via environment; never stored in the repo.
"""
from __future__ import annotations
import json, os, subprocess, sys
from pathlib import Path

def run_step(label, cmd, timeout=300):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True,
                             shell=False, timeout=timeout)
    except subprocess.TimeoutExpired:
        print(f"FAIL-CLOSED: {label} timed out", file=sys.stderr); raise SystemExit(2) from None
    if res.returncode != 0:
        print(f"FAIL-CLOSED: {label} -> {res.stderr.strip()}", file=sys.stderr)
        raise SystemExit(res.returncode)
    return res

def count_anomalies(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return sum(len(v) for v in data.get("subagent_payloads", {}).values()), data

def require_key(env=None):
    env = os.environ if env is None else env
    if not env.get("SWEEP_HMAC_KEY", "").strip():
        print("FAIL-CLOSED: SWEEP_HMAC_KEY not set", file=sys.stderr)
        raise SystemExit(1)

def plan(total_anomalies):
    """Zero anomalies: skip LLM sub-agents, render empty report."""
    return {"run_llm": total_anomalies > 0, "render_report": True}
