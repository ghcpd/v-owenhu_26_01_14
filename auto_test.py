"""Automatic test runner that detects the environment and runs platform tests.
It runs tests for input_backup.py (expecting vulnerabilities) and input.py (expecting fixes),
captures output and writes logs/test_run.log with timestamps and final status.
"""
import os
import sys
import subprocess
import platform
import shutil
from datetime import datetime

LOG_PATH = os.path.join("logs", "test_run.log")


def now_ts() -> str:
    return datetime.utcnow().isoformat() + "Z"


def run_command(cmd, timeout=None):
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=False, text=True)
    out, _ = proc.communicate(timeout=timeout)
    return proc.returncode, out


def run_single_test(script_path, target_module):
    if platform.system() == "Windows":
        cmd = [sys.executable, script_path, target_module]
    else:
        cmd = [sys.executable, script_path, target_module]
    return run_command(cmd)


def ensure_logs_dir():
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)


def main():
    ensure_logs_dir()
    entries = []
    # run backup tests first
    for module in ["input_backup.py", "input.py"]:
        path = os.path.abspath(module)
        entries.append({"module": module, "start": now_ts()})
        rc, out = run_single_test(os.path.join("tests", "test_runner.py"), path)
        entries[-1].update({"rc": rc, "output": out, "end": now_ts()})

    # Evaluate results: we expect backup to FAIL security checks (rc==0) and fixed to PASS (rc==0)
    backup_ok = entries[0]["rc"] == 0
    fixed_ok = entries[1]["rc"] == 0
    overall = backup_ok and fixed_ok

    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(f"{now_ts()} - AUTO-TEST RUN\n")
        for e in entries:
            f.write(f"{e['start']} - {e['module']} - rc={e['rc']}\n")
            f.write(e['output'])
            f.write("\n---\n")
        status = "TEST PASSED" if overall else "TEST FAILED"
        f.write(f"{now_ts()} - {status}\n\n")

    print(f"Overall: {'PASS' if overall else 'FAIL'}")
    sys.exit(0 if overall else 4)


if __name__ == "__main__":
    main()
