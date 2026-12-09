#!/usr/bin/env bash
# Refresh everything: download sources, rebuild the tables, redraw the charts, stamp the README.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
"$PY" -I src/fetch.py data
"$PY" -I src/build.py data output
"$PY" -I src/chart.py output
"$PY" -I src/stamp.py data output README.md
