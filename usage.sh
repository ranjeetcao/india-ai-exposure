#!/usr/bin/env bash
# Refresh the measured-usage data: download each provider's file, keep the India rows,
# rebuild the side-by-side tables, redraw the usage chart and update the README.
# Separate from run.sh, which refreshes the exposure estimate. The Anthropic file is about 220 MB.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
for provider in onet anthropic openai google; do
  "$PY" -I src/refresh_provider.py "$provider"
done
"$PY" -I src/usage.py output README.md
"$PY" -I src/chart.py output usage
