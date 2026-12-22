#!/usr/bin/env sh
# NOROTRON has no required dependencies. This verifies the checkout only.
set -eu
cd "$(dirname "$0")/.."
python3 scripts/check.py
echo "Install OK: no downloads, no weights, no network."
