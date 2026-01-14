#!/usr/bin/env bash
# Run tests (Linux / macOS)
set -euo pipefail

# Provide ephemeral test environment variables (do NOT use production secrets here)
export LOCAL_ENCRYPTION_PASSPHRASE="test-passphrase"
export CLOUD_PROJECT_ID="test-project"
export DIAG_TOKEN="diag-token-sample"

python -u test_runner.py
