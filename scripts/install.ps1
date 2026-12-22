# NOROTRON has no required dependencies. This verifies the checkout only.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
python scripts/check.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Install OK: no downloads, no weights, no network."
Write-Host "Optional Windows hands: pip install -r src/hands-mcp/requirements-windows.txt"
