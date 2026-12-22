"""Architectural seam guards, clean-room.

Shared redaction for OCR and UIA text, approval binding against
time-of-check/time-of-use drift, RAG abstain escalation, and
state-aware LoopGuard keys.
"""
import hashlib, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hands-mcp"))
from redaction import redact_text  # noqa: E402

URL_TOKEN = re.compile(r"([?&](?:token|key|secret|password|auth)=)[^&\s]+", re.I)
BEARER_RE = re.compile(r"\bBearer\s+[A-Za-z0-9._-]{8,}\b", re.I)

def redact_shared(text):
    """One redactor for OCR text and raw UIA strings."""
    out, hits = redact_text(text or "")
    out, n = URL_TOKEN.subn(r"\1[REDACTED:url-token]", out)
    if n: hits.append({"type": "url-token", "count": n})
    out, n = BEARER_RE.subn("Bearer [REDACTED:bearer]", out)
    if n: hits.append({"type": "bearer", "count": n})
    return out, hits

def redact_uia_tree(node):
    """Deep-redact every string in a UIA tree before Vault/PWA."""
    if isinstance(node, str):
        return redact_shared(node)[0]
    if isinstance(node, list):
        return [redact_uia_tree(item) for item in node]
    if isinstance(node, dict):
        return {key: redact_uia_tree(value) for key, value in node.items()}
    return node

def _hash(value):
    body = json.dumps(value, sort_keys=True, default=str).encode()
    return hashlib.sha256(body).hexdigest()

def bind_approval(message_id, action, arguments, ui_state):
    """Bind approval to exact action, arguments, and observed UI state."""
    payload = {
        "message_id": message_id,
        "action": action,
        "arguments_hash": _hash(arguments),
        "ui_state_hash": _hash(ui_state),
    }
    payload["approval_hash"] = _hash(payload)
    return payload

def verify_approval(binding, action, arguments, ui_state):
    """Fail closed if action, arguments, or desktop state shifted."""
    expected = bind_approval(binding["message_id"], action, arguments, ui_state)
    return expected == binding

def route_rag_result(result):
    """Abstention escalates ask-first; never ungrounded fallback."""
    if result.get("abstain"):
        return {"route": "security_ask_first", "fallback": None,
                "reason": result.get("reason", "insufficient evidence")}
    return {"route": "answer_with_provenance", "fallback": None,
            "sources": result.get("sources", [])}

def loop_key(action_type, target, state):
    """State-advancing retries get a new key; true spin repeats."""
    return (action_type, target, _hash(state))
