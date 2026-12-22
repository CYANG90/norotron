# Architecture

```mermaid
flowchart TD
    Owner[Owner authority] --> Core[Agent core local model]
    Core --> Vault[Neural Vault temporal evidence]
    Vault --> RAG[RAG hybrid retrieval provenance abstain]
    Core --> Hands[Hands UIA observe act verify]
    Hands --> Redact[Shared OCR + UIA redaction before Vault/PWA]
    RAG -->|abstain: ask-first, no fallback| Security
    Pair -->|approval bound to args + UI state hash| Hands
    Core --> Guard[LoopGuard keyed on action target state hash]
    Security --> Network[Network loopback firewall VPN]
    Core --> Security[Security ask-first quarantine loopback]
    Owner --> Pair[PWA pairing short-lived code]
    Pair --> PWA[Mobile PWA approvals]
    PWA --> Core
    Scheduler[Scheduler quiet hour kill switch] --> Sweep[Security sweep slices workers triage gate]
    Sweep -->|alert high tamper incomplete| Owner
    Sweep --> Security
```

Principles: owner authority, execution separated from verification, no
COMPLETED before VERIFYING with evidence, preserve desktop state,
minimum disclosure, originals preserved, superseded never current.
Seam guards (shared redaction, approval TOCTOU binding, abstain
escalation, state-aware loop keys): see `architectural-seams.md`.
Scheduled sweep (quiet-hour slices, sequential workers, fail-closed
triage gate, signed baseline): see `scheduled-security-sweep.md`.
