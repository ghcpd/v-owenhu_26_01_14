#!/usr/bin/env bash
set -euo pipefail
FILE=${1:-input.py}
if [ -x .venv/bin/python ]; then
  PY=.venv/bin/python
elif [ -x .venv/Scripts/python.exe ]; then
  PY=.venv/Scripts/python.exe
else
  PY=python
fi
"$PY" -u test_runner.py "$FILE"
