# Architectural Seams

Boundaries where a local agent can leak, drift, hallucinate, spin,
or quietly stop watching — and the guard placed on each. Reference
implementation: `src/security/seams.py`, covered by
`tests/test_core.py` (class `T5`); the scheduled sweep adds
`src/security/scheduled_sweep.py` (class `T6`).

## 1. UIA text leaks around OCR redaction

Redacting OCR output is not enough. The UIA accessibility tree also
returns raw strings: window titles, browser address bars, notification
text, visible tokens. One shared redactor (`redact_shared`) sits in
front of both paths, and `redact_uia_tree` deep-redacts every string
in a UIA dump before anything reaches Neural Vault or the Mobile PWA.
Patterns cover email, phone, common token shapes, card-like numbers,
URL query credentials, and bearer headers.

Honest limit: pattern redaction reduces exposure, it is not a proof
that arbitrary text is clean. Minimum disclosure still applies —
send/store the least text the task needs.

## 2. Approval TOCTOU (time-of-check to time-of-use)

An approval is only valid for the exact action the owner saw.
`bind_approval` ties the protocol message ID to hashes of the action
arguments and the observed UI state; `verify_approval` recomputes
the binding at execution time. If the desktop state shifted, the
arguments changed, or the action differs, verification fails and
Hands must fail closed: stop and re-ask, never execute on a stale
approval.

## 3. Abstain-to-gate handoff

RAG abstention is an anti-hallucination boundary, not a dead end for
the model to improvise around. `route_rag_result` sends an abstention
directly to a Security ask-first escalation with no fallback, so the
agent core never answers from ungrounded parametric weights when
retrieval found no current, sufficient evidence. A grounded result
routes to answer-with-provenance, sources attached.

## 4. Validator vs. LoopGuard friction

If Validators reject an action for insufficient evidence and the agent
retries after gathering more, that retry is progress, not a spin
loop. `loop_key` keys LoopGuard on `(action_type, target, state_hash)`
instead of raw step count: a state-advancing retry gets a new key,
while a true repeat — same action, same target, same state — still
trips the guard.

## 5. Scheduled sweep: incomplete must never read as clean

A daily security sweep has its own seam: a partial scan that
reports "clean" is worse than no scan, because it manufactures
confidence. The sweep guards (`scheduled_sweep.py`) fail closed —
kill switch honored, one run at a time under an overlap lock,
findings deduped by (worker, item) at highest severity, and a
triage gate where any worker error, truncated slice, or missing
slice forces review. Alerts fire only on high/critical findings,
baseline tampering, or incompleteness. Full process:
`scheduled-security-sweep.md`.

## Status

Clean-room reference guards with synthetic tests. The owner wires
them into Hands, the PWA approval flow, the agent core, LoopGuard,
and the OS scheduler; they do not replace pairing/auth, transport
security, or ask-first approval itself.
