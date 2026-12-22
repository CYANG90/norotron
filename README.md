# NOROTRON — Local Agent Architecture (Clean-Room Public Package)

A model-home replica of a private local-agent architecture: local model host,
computer-use hands, safety gates, temporal memory design, agent protocol,
training drills, desktop companion, and a mobile PWA companion.

This package contains **no personal data, no model weights, no secrets, no
chat logs, and no private memory**. Everything here is freshly written generic
code, templates with placeholders, and synthetic examples.

## Layers
1. `src/hands-mcp/` — computer-use hands: observe, act, verify. Ask-first.
2. `src/loopguard/` — identical-action / idle-poll loop breaker, fail-closed.
3. `src/agent-protocol/` — negotiated, versioned, integrity-checked messages.
4. `src/validators/` — strict JSON / estimative / completion validators.
5. `docs/` — architecture, install (Windows), safety hardcodes, training.
6. `prompts/` — personality + rules templates (placeholders only).
7. `config/` — example configs (no real hosts, tokens, or paths).
8. `mobile-pwa/` — installable phone companion (status/approvals/chat mock).
9. `desktop-companion/` — desktop status/health companion notes + stub.
10. `examples/` — synthetic memory + drills.

## Quick start
```bash
python3 -m pytest tests -q        # or: python3 -m unittest discover tests
python3 scripts/secret_scan.py .
```
Install a local model host and official weights separately (see
`docs/install-windows.md`); weights are never shipped in this repo.

## Status / honesty
Reference architecture, not a turnkey clone of any private system. Hands and
PWA are safe stubs/mocks: they refuse destructive actions by default and store
no tokens. Measure your own agent; do not quote anyone else's scores.

## License
Apache-2.0. See `LICENSE`.
