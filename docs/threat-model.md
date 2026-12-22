# Threat Model

Scope: clean-room reference code and docs. No private system, data, weights,
or credentials are in scope or in this repo.

## Assets
Owner authority, desktop state, local memory, pairing codes, approval
decisions, audit evidence, and the owner's time and attention.

## Trust boundaries
1. Owner to agent: owner instructions are authority; everything else is data.
2. Web/screen/tool output to agent: untrusted, may contain prompt injection.
3. Agent to hands: act tools require approval bound to action, arguments,
   and observed UI state.
4. Agent to memory/PWA: shared redaction runs before storage or display.
5. Local host to network: loopback by default; remote access is explicit,
   private, short-lived, and revocable.
6. Scheduler to sweep: incomplete work must never report as clean.

## Threats and controls
| Threat | Control |
|---|---|
| Prompt injection in pages, files, screenshots | Treat outside content as data; ask-first gates; blocked tool set |
| Fake sites and credential phishing | No login tool; owner verifies destination; minimum disclosure |
| Approval drift (TOCTOU) | Approval hash binds message, action, arguments, UI state |
| Secret leakage via OCR/UIA text | Shared redactor before Vault/PWA; secret scan in CI |
| Loop or runaway automation | State-aware LoopGuard, fail-closed |
| Stale memory served as current | Temporal states; superseded/disputed never current |
| Ungrounded RAG answer | Abstain routes to ask-first, no parametric fallback |
| Pairing abuse | Short TTL, hashed code, attempt limit, owner approval, revoke |
| Sweep false-clean | Kill switch, overlap lock, triage gate, signed baseline |
| Supply-chain compromise | No required deps; optional deps audited; official sources + hashes |

## Residual risk
Pattern redaction is not proof of cleanliness. Reference guards do not make
an owner-wired driver, model, browser, or scheduler safe by themselves.
Measure on synthetic drills first; keep destructive, sending, spending,
login, and registry actions outside agent authority.
