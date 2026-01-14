#!/usr/bin/env bash
set -euo pipefail
python -m pip install --upgrade -r requirements.txt >/dev/null
python tests/test_runner.py "$@"
