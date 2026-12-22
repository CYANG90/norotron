# Architecture

```
Owner (authority)
  |-- Desktop companion (status, health, approvals)
  |-- Mobile PWA (status, approvals, chat mock; no token storage)
  v
Agent core (local model host, official weights, hash-verified)
  |-- Prompts/templates (personality, hardcodes, teach cards)
  |-- Neural Vault design (temporal evidence memory, synthetic examples)
  |-- Validators (strict JSON, estimative, completion evidence)
  |-- LoopGuard (identical act x2 / idle poll x3 / caps, fail-closed)
  |-- Agent protocol (negotiate, message IDs, integrity, retry)
  v
Hands (observe -> plan -> act -> verify)
  screenshot / UIA tree / OCR / mouse / keyboard, Ask-first gates
```

Principles: owner authority; execution separated from verification; no
COMPLETED before VERIFYING with evidence; same tool+args+result twice means
stop, change route, report once; preserve desktop state; minimum disclosure.

Memory design (Neural Vault pattern): original evidence preserved, summaries
are views never replacements, hash = integrity not truth, temporal
active/superseded/disputed states with recorded/valid dates, superseded facts
never served as current, retrieval metrics never quoted as answer quality.
