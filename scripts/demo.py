"""One-command synthetic demo. No screen, network, or personal data."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for part in ("loopguard", "agent-protocol", "validators", "hands-mcp", "memory", "pairing", "security"):
    sys.path.insert(0, str(ROOT / "src" / part))

import protocol  # noqa: E402
import seams  # noqa: E402
import server  # noqa: E402
import temporal_store  # noqa: E402
from loopguard import LoopGuard, LoopStop  # noqa: E402


def main() -> int:
    print("NOROTRON synthetic demo")
    print("hands blocked without approval:", server.call("click"))
    msg = protocol.envelope({"task": "observe"})
    deduper = protocol.Deduper()
    print("protocol:", deduper.accept(msg), deduper.accept(msg))
    store = temporal_store.TemporalStore()
    old = store.add("favorite color blue")
    store.supersede(old["id"], "favorite color orange")
    print("current memory:", [r["text"] for r in store.current()])
    print("rag abstain:", seams.route_rag_result({"abstain": True}))
    guard = LoopGuard()
    guard.record("click", "save", "ok")
    try:
        guard.record("click", "save", "ok")
    except LoopStop as exc:
        print("loopguard:", exc)
    print("demo OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
