#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <module-path>"
  exit 2
fi
MODULE_PATH="$1"
python -u "${PWD}/tests/test_runner.py" "${MODULE_PATH}"