#!/usr/bin/env bash
# Report whether any source has changed since the last refresh. Changes nothing.
set -euo pipefail
cd "$(dirname "$0")"
"${PYTHON:-python3}" -I src/check.py output
