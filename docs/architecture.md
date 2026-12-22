# Architecture v0.4

```mermaid
flowchart TD
    Owner[Owner authority] --> Core[Agent core local model]
    Core --> Vault[Neural Vault temporal evidence]
    Vault --> RAG[RAG hybrid retrieval provenance abstain]
    Core --> Hands[Hands UIA observe act verify]
    Hands --> Redact[OCR redaction]
    Core --> Guard[LoopGuard]
    Security --> Network[Network loopback firewall VPN]
    Core --> Security[Security ask-first quarantine loopback]
    Owner --> Pair[PWA pairing short-lived code]
    Pair --> PWA[Mobile PWA approvals]
    PWA --> Core
```

Principles: owner authority, execution separated from verification, no
COMPLETED before VERIFYING with evidence, preserve desktop state,
minimum disclosure, originals preserved, superseded never current.
