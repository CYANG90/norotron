"""Hands MCP: observe / act / verify with Ask-first safety.

Safe by default:
- observe: screen size + optional screenshot hash, no upload, no storage
  unless the caller passes an explicit local path.
- act: click/type/key require approved=True or a named scope.
- verify: re-observe and compare hash/state, evidence before COMPLETED.
- blocked: delete, send, spend, login, registry, shutdown, always.

Real drivers plug in behind this interface: Windows UIA, screenshot/OCR,
mouse/keyboard. This reference implementation never touches a screen
unless a driver is explicitly wired by the owner.
"""
import hashlib

TOOLS = ["screenshot", "uia_tree", "mouse_move", "click", "type_text",
         "press_key", "verify"]
BLOCKED = {"delete", "send", "spend", "login", "registry", "shutdown"}
ACT_TOOLS = {"click", "type_text", "press_key", "mouse_move"}


def _hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def observe(driver=None):
    """Observe without acting. Driver may supply screenshot bytes/size."""
    if driver is None:
        return {"ok": True, "tool": "screenshot", "driver": "none",
                "note": "wire a local driver; nothing captured, nothing sent"}
    shot = driver.screenshot()
    return {"ok": True, "tool": "screenshot",
            "size": getattr(driver, "size", None),
            "sha256": _hash_bytes(shot), "bytes": len(shot)}


def verify(before_hash, driver=None):
    """Verify by read-back: evidence, not command exit."""
    now = observe(driver)
    if driver is None:
        return {"ok": False, "error": "no driver wired, cannot verify"}
    return {"ok": now["sha256"] != before_hash, "before": before_hash,
            "after": now["sha256"], "changed": now["sha256"] != before_hash}


def call(tool, args=None, approved=False, scope=None, driver=None):
    args = args or {}
    if tool in BLOCKED:
        return {"ok": False, "error": "blocked tool"}
    if tool not in TOOLS:
        return {"ok": False, "error": "unknown tool"}
    if tool == "screenshot":
        return observe(driver)
    if tool == "verify":
        return verify(args.get("before_hash", ""), driver)
    if tool in ACT_TOOLS and not approved and not scope:
        return {"ok": False, "error": "NEEDS_APPROVAL ask-first"}
    if driver is None:
        return {"ok": False, "error": "approved, but no driver wired"}
    result = driver.act(tool, args)
    return {"ok": True, "tool": tool, "scope": scope, "result": result,
            "note": "verify by read-back before COMPLETED"}


if __name__ == "__main__":
    print("hands-mcp tools:", TOOLS)
