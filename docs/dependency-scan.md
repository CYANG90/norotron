# Dependency Scan

Required runtime dependencies: none. The reference code uses only the
Python standard library, which keeps install and audit surface small.

Optional Windows hands dependencies live in
`src/hands-mcp/requirements-windows.txt` (`pywinauto`, `Pillow`) and in the
`windows` extra in `pyproject.toml`.

## Scan
CI runs `.github/workflows/dependency-scan.yml` weekly and on demand:

```bash
python -m pip install pip-audit
pip-audit -r src/hands-mcp/requirements-windows.txt
```

## Rules
- Install only from official sources; verify hashes for manual downloads.
- Pin or raise minimums when an advisory affects an optional dependency.
- A clean scan is evidence at scan time, not a permanent safety claim.
- Never add a dependency for convenience when the standard library suffices.
