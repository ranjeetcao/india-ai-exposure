#!/usr/bin/env bash
# Refresh the exposure estimate: download the sources, rebuild the tables, redraw the chart,
# stamp the README. The source files are kept in sources/ and committed with the results, so
# the tests can rebuild the published tables from them.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
"$PY" -I src/fetch.py sources
"$PY" -I src/build.py sources output
"$PY" -I src/chart.py output
"$PY" -I src/stamp.py sources output README.md
