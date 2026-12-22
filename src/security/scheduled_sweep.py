"""Scheduled security sweep guards, clean-room.

Reference guards for a quiet-hour, low-resource host sweep: kill
switch, no-overlap lock, sequential token-budgeted worker batches,
finding dedupe, a fail-closed triage gate, HMAC baseline signing,
and a report-retention plan. Collectors, the local model, and the
OS scheduler are owner-wired; nothing here scans, deletes, or
remediates on its own. See docs/scheduled-security-sweep.md.
"""
import hashlib, hmac, json, os
from pathlib import Path

# Worker slices run one at a time, in this order, so a small local
# model is never asked to hold every slice in context at once.
SLICES = ("persistence", "network", "files", "folder_fim")

SEVERITY_RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
ALERT_SEVERITIES = frozenset({"high", "critical"})


def kill_switch_present(kill_switch_path):
    """Owner pause: if the kill-switch file exists, skip the run."""
    return Path(kill_switch_path).exists()


class OverlapLock:
    """Exclusive lock file so two scheduled sweeps never overlap.

    acquire() returns True only for the first holder; a second
    scheduled run sees the lock, skips, and reports the skip rather
    than queueing behind or racing the running sweep. release()
    removes the lock only if this holder still owns it.
    """

    def __init__(self, lock_path):
        self.lock_path = Path(lock_path)
        self._token = None

    def acquire(self):
        token = f"{os.getpid()}:{os.urandom(8).hex()}"
        try:
            fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False
        with os.fdopen(fd, "w") as fh:
            fh.write(token)
        self._token = token
        return True

    def release(self):
        if self._token is None:
            return False
        token, self._token = self._token, None
        try:
            held = self.lock_path.read_text().strip()
        except OSError:
            return False
        if held != token:
            return False
        self.lock_path.unlink(missing_ok=True)
        return True

    def __enter__(self):
        if not self.acquire():
            raise RuntimeError("sweep already running; skip this run")
        return self

    def __exit__(self, *exc):
        self.release()
        return False


def batch_items(items, char_budget):
    """Split one slice into sequential batches under a char budget.

    The budget is a stand-in for a token budget: estimate each item
    by its compact JSON size. A single item larger than the budget
    still gets its own batch (flagged by size), never silently
    dropped or truncated here; truncation is the caller's explicit,
    reported decision.
    """
    if char_budget <= 0:
        raise ValueError("char_budget must be positive")
    batches, current, used = [], [], 0
    for item in items:
        size = len(json.dumps(item, sort_keys=True, default=str))
        if current and used + size > char_budget:
            batches.append(current)
            current, used = [], 0
        current.append(item)
        used += size
    if current:
        batches.append(current)
    return batches


def _normalize_item(item):
    return " ".join(str(item).strip().lower().split())


def dedupe_findings(worker_results):
    """One finding per (worker, normalized item), highest severity.

    Input shape: {worker: {"findings": [...], ...}}. Returns a new
    dict in the same shape; the input is not mutated. Findings
    without an item key are kept as-is (never merged away).
    """
    out = {}
    for worker, data in worker_results.items():
        best, order = {}, []
        for finding in data.get("findings", []):
            item = finding.get("item")
            if item is None:
                key = ("__unkeyed__", len(order))
            else:
                key = _normalize_item(item)
            if key not in best:
                best[key] = finding
                order.append(key)
            else:
                old = SEVERITY_RANK.get(str(best[key].get("severity", "")).lower(), -1)
                new = SEVERITY_RANK.get(str(finding.get("severity", "")).lower(), -1)
                if new > old:
                    best[key] = finding
        merged = dict(data)
        merged["findings"] = [best[key] for key in order]
        out[worker] = merged
    return out


def triage_gate(worker_results, baseline_tampered=False, expected_slices=SLICES):
    """Fail-closed alert decision for one sweep.

    An incomplete scan is never clean: any worker error, truncated
    slice, or missing expected slice forces review. Alert only on
    high/critical findings, a tampered baseline, or incompleteness;
    a complete scan with only lower findings stays quiet.
    """
    reasons = []
    incomplete = False
    for slice_name in expected_slices:
        if slice_name not in worker_results:
            incomplete = True
            reasons.append(f"missing slice: {slice_name}")
    has_high = False
    for worker, data in worker_results.items():
        if data.get("error"):
            incomplete = True
            reasons.append(f"worker error: {worker}")
        if data.get("truncated"):
            incomplete = True
            reasons.append(f"truncated slice: {worker}")
        for finding in data.get("findings", []):
            if str(finding.get("severity", "")).lower() in ALERT_SEVERITIES:
                has_high = True
    if has_high:
        reasons.append("high/critical finding")
    if baseline_tampered:
        reasons.append("baseline integrity check failed")
    needs_review = incomplete or has_high or baseline_tampered
    return {
        "status": "alert" if needs_review else "clean",
        "alert": needs_review,
        "clean": not needs_review,
        "incomplete_scan": incomplete,
        "has_high_risk": has_high,
        "baseline_tampered": bool(baseline_tampered),
        "needs_review": needs_review,
        "reasons": reasons,
    }


def sign_baseline(data, signing_key):
    """HMAC-SHA256 hex digest of baseline bytes.

    The signing key is owner-supplied from a vault at runtime and
    never stored in this repo or beside the baseline it protects.
    Verify before trusting a baseline comparison; re-sign only
    after a completed, gated sweep updates the baseline.
    """
    return hmac.new(signing_key, data, hashlib.sha256).hexdigest()


def verify_baseline(data, signing_key, expected_digest):
    return hmac.compare_digest(sign_baseline(data, signing_key), expected_digest)


def retention_plan(report_names, keep=30):
    """Plan report retention: keep the newest N, prune the rest.

    Report names are expected to sort chronologically (timestamped
    names). This returns a plan only; deleting is the owner's
    explicit step, never a side effect of planning.
    """
    if keep < 0:
        raise ValueError("keep must be >= 0")
    ordered = sorted(report_names)
    if keep == 0:
        return {"keep": [], "prune": ordered}
    return {"keep": ordered[-keep:], "prune": ordered[:-keep]}
