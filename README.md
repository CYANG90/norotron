![NOROTRON](assets/norotron-banner-v3.png)

# NOROTRON — Local-First Agent Architecture

[![License](https://img.shields.io/badge/license-Apache--2.0-orange.svg)](LICENSE)
[![Tests](https://github.com/CYANG90/norotron/actions/workflows/tests.yml/badge.svg)](https://github.com/CYANG90/norotron/actions/workflows/tests.yml)
[![Local-first](https://img.shields.io/badge/local--first-private%20by%20design-black.svg)](#privacy)
[![Clean-room](https://img.shields.io/badge/clean--room-no%20personal%20data-black.svg)](#privacy)

A clean-room reference architecture for a private local agent, designed and
directed by an aspiring AI architect: local model host, computer-use UIA
hands, LoopGuard, safety gates, Neural Vault temporal memory, RAG design,
OCR redaction, a fail-closed scheduled security sweep (orchestrator chain, HMAC-sealed baseline, DPAPI-vaulted key, zero-anomaly LLM skip), fail-closed VRAM swap (one GPU shared between the local model host and a ComfyUI art renderer: unload, verify, render, restore), agent protocol, training
drills, desktop companion, and mobile PWA pairing. Private system stays
local, public package contains no personal data, secrets, or private
memory.

![NOROTRON demo](assets/norotron-demo.gif)

![NOROTRON architecture](assets/architecture.svg)

## Architecture

```mermaid
flowchart TD
    Owner[Owner: authority] --> Core[Agent core: local model host]
    Core --> Vault[Neural Vault: temporal evidence]
    Vault --> RAG[RAG: hybrid retrieve, rerank, provenance, abstain]
    Core --> Guard[LoopGuard: stop loops]
    Core --> Proto[Protocol: IDs, integrity]
    Core --> Valid[Validators: evidence]
    Core --> Hands[Hands UIA: observe, act, verify]
    Hands --> Redact[Shared OCR + UIA redaction: before Vault/PWA]
    RAG -->|abstain| Security
    Hands --> Desktop[Desktop: screenshot, UIA, input]
    Owner --> Pair[Pairing: short-lived code, owner approval]
    Pair --> PWA[Mobile PWA: status, approvals]
    PWA --> Core
    Core --> Security[Security: ask-first, quarantine]
    Security --> Network[Network: loopback, firewall, private VPN]
    Scheduler[Scheduler: quiet hour, kill switch] --> Sweep[Sweep orchestrator: prefilter, HMAC verify, triage gate]
    Sweep -->|0 anomalies| Skip[Skip LLM sub-agents]
    Sweep -->|anomalies| Workers[LLM sub-agents]
    Sweep -->|Alerts: high, tamper, incomplete| Owner
    Sweep --> Security
    Core --> Swap[VRAM swap: unload, verify, render, restore]
    Swap --> Art[ComfyUI art: image + animation LoRAs]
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

## Layers
1. `src/hands-mcp/` — computer-use hands: observe, act, verify. Ask-first.
2. `src/loopguard/` — identical-action / idle-poll loop breaker, fail-closed.
3. `src/agent-protocol/` — negotiated, versioned, integrity-checked messages.
4. `src/validators/` — strict JSON / estimative / completion validators.
5. `docs/` — architecture, Neural Vault design, install, safety, training, roadmap.
6. `prompts/` — personality + rules templates, placeholders only.
7. `config/` — example configs, no real hosts, tokens, or paths.
8. `mobile-pwa/` — installable phone companion, status/approvals/chat mock.
9. `desktop-companion/` — desktop status/health companion.
10. `examples/` — synthetic memory + drills.
11. `src/vram-swap/` — fail-closed GPU tenant swap between the model
    host and ComfyUI: verified unload, render, verified reload.
    Loopback only, key from environment, dynamic host discovery.
12. `src/security/` — seam guards (shared OCR/UIA redaction, approval
    binding, RAG abstain escalation, state-aware LoopGuard keys) and
    scheduled-sweep guards (kill switch, overlap lock, triage gate) and
    `sweep_orchestrator.py` (fail-closed chain, shell=False, HMAC
    baseline, key from OS vault/DPAPI outside workspace, zero-anomaly
    LLM skip).

## Quick start (one command)
No required dependencies. Python 3.11+ only.

```bash
python3 scripts/check.py   # compile + tests + secret scan + verify + demo
python3 scripts/demo.py    # synthetic demo only
./scripts/install.sh       # same verification, no downloads
```

Windows: `scripts\install.ps1`. Optional Windows hands dependencies:
`pip install -r src/hands-mcp/requirements-windows.txt`.
Install a local model host and official weights separately, see
`docs/install-windows.md`. Weights are never shipped in this repo.

## Privacy
No personal data, no model weights, no secrets, no chat logs, no private
memory. Fresh generic code, templates with placeholders, synthetic examples.
Local servers bind `127.0.0.1` only. Ask-first by default.

## Status / honesty
Reference architecture, not a turnkey clone of any private system. Hands UIA driver (v0.2, Windows) is safe-by-default: observe/verify work locally, act tools require
approval or a named scope, destructive tools are blocked. PWA pairing reference included.
Measure your own agent; do not quote anyone else's scores.

## Roadmap
See `docs/roadmap.md`.

## License
Apache-2.0. See `LICENSE`.

## Docs
Start with the [documentation map](docs/README.md). Key pages:
[threat model](docs/threat-model.md),
[ADR 0001](docs/adr/0001-local-first-ask-first.md),
[architectural seams](docs/architectural-seams.md),
[dependency scan](docs/dependency-scan.md).
