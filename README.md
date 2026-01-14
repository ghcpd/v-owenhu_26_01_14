# Security audit and test harness

Overview

- `input_backup.py` — Backup of the original source (unchanged, preserved for comparison).
- `input.py` — Hardened/secure implementation (reads secrets from environment, safe XML parsing, safe subprocess usage, secure encryption helpers).
- `report.json` — Structured audit report listing findings, severity, affected lines, and fixes.
- `test_runner.py` — Portable Python test harness. Can test a single module (pass filename) or both modules.
- `run_test.sh` / `run_test.bat` — Platform test scripts for Linux/macOS and Windows. They set ephemeral test environment variables and run the tests.
- `auto_test.py` — Automatic test executor. Detects environment, runs platform script, runs per-module tests, and writes `logs/test_run.log` with timestamps and final status.
- `requirements.txt` — Minimal Python dependencies (`lxml`, `pycryptodome`).
- `Dockerfile` — Container image that installs requirements and runs `auto_test.py` by default.
- `setup.sh` — Simple helper to create a venv and install requirements.
- `logs/test_run.log` — Created by `auto_test.py` when tests run.

Setup

1. Create a virtual environment and install dependencies (Linux/macOS):

   . ./setup.sh

   For Windows, create a venv and run:

   python -m venv .venv
   .\.venv\Scripts\activate
   pip install -r requirements.txt

Running tests

- Linux/macOS:
  - Make `run_test.sh` executable: `chmod +x run_test.sh`
  - Run: `./run_test.sh`

- Windows:
  - Run: `run_test.bat`

Automatic testing

- Run `auto_test.py` directly (it detects the platform and runs the appropriate scripts):

  python -u auto_test.py

- `auto_test.py` writes detailed logs to `logs/test_run.log`. Each test entry includes an ISO8601 UTC timestamp, the module tested, captured output, the exit code, and a final status line `TEST PASSED` or `TEST FAILED`.

Docker

- Build the image:

  docker build -t secure-audit .

- Run it (it runs `auto_test.py` by default):

  docker run --rm secure-audit

Notes

- Secrets must be provided via environment variables in real deployments. The test scripts set ephemeral test values only for demonstration.
- The secure `input.py` intentionally omits cloud API implementations to avoid embedding credentials. Provide `SERVICE_ACCOUNT_JSON_PATH`, `CLOUD_PROJECT_ID`, and `DIAG_TOKEN` via environment for real sync operations.
