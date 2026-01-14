# Security Audit and Test Suite

Overview
- `input_backup.py`: Original source (backup, contains vulnerabilities).
- `input.py`: Hardened version with security fixes.
- `report.json`: Structured report of found vulnerabilities and applied fixes.
- `test_runner.py`: Static + functional tests for a target file.
- `run_test.sh` / `run_test.bat`: Wrapper scripts to run `test_runner.py` (Linux/macOS and Windows respectively).
- `auto_test.py`: Detects OS, runs tests for `input_backup.py` and `input.py`, logs results to `logs/test_run.log` and prints final status `TEST PASSED` or `TEST FAILED`.
- `requirements.txt`, `Dockerfile`, `setup.sh`: Environment replication and setup.

Setup
1. Linux/macOS:
   - chmod +x setup.sh run_test.sh
   - ./setup.sh

2. Windows:
   - python -m venv .venv
   - .venv\Scripts\activate
   - pip install -r requirements.txt

Docker
- Build: `docker build -t oswe-mini-prime .`
- Run: `docker run --rm oswe-mini-prime`

Running Tests
- Linux/macOS:
  - `./run_test.sh input.py` to test the fixed file
  - `./run_test.sh input_backup.py` to test the backup file
- Windows:
  - `run_test.bat input.py`
  - `run_test.bat input_backup.py`

Automatic Test Runner
- `python auto_test.py` will run tests for both files and append logs to `logs/test_run.log`.
- Log entries include timestamps and a final `TEST PASSED` or `TEST FAILED` line.

Interpreting Logs
- Each entry is prefixed with a UTC timestamp in ISO format.
- `TEST PASSED` means the original backup failed the security checks and the fixed `input.py` passed.
- `TEST FAILED` indicates the expected conditions were not met.
