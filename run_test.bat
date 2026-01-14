@echo off
REM Run tests (Windows)
setlocal

REM Provide ephemeral test environment variables (do NOT use production secrets here)
set LOCAL_ENCRYPTION_PASSPHRASE=test-passphrase
set CLOUD_PROJECT_ID=test-project
set DIAG_TOKEN=diag-token-sample

python -u test_runner.py
endlocal
