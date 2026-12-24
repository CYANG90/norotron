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
    Scheduler[Scheduler quiet hour kill switch] --> Sweep[Sweep orchestrator prefilter HMAC triage]
    Sweep -->|0 anomalies skip LLM| Report[Report]
    Sweep -->|anomalies| Workers[LLM sub-agents]
    Sweep -->|Alerts: high, tamper, incomplete| Owner
    Sweep --> Security
```

```plaintext
Owner: authority
Security: ask-first, quarantine
Alerts: high, tamper, incomplete

Agent core: local model host
Neural Vault: temporal evidence
RAG: hybrid retrieve, rerank, provenance, abstain
LoopGuard: stop loops

Protocol: IDs, integrity
Validators: evidence
Shared OCR + UIA redaction: before Vault/PWA

Hands UIA: observe, act, verify
Desktop: screenshot, UIA, input

Pairing: short-lived code, owner approval
Mobile PWA: status, approvals
Network: loopback, firewall, private VPN
```

Principles: owner authority, execution separated from verification, no
COMPLETED before VERIFYING with evidence, preserve desktop state,
minimum disclosure, originals preserved, superseded never current.
Seam guards (shared redaction, approval TOCTOU binding, abstain
escalation, state-aware loop keys): see `architectural-seams.md`.
Scheduled sweep (orchestrator chain via subprocess shell=False,
prefilter, HMAC-sealed baseline with key in OS vault/DPAPI outside
workspace, zero anomalies skips LLM sub-agents, fail-closed triage
gate): see `scheduled-security-sweep.md`. VRAM swap (one GPU, model
host and ComfyUI renderer as verified tenants, fail-closed unload
and reload): see `vram-swap.md`. Architecture picture:
`assets/architecture.svg`.
