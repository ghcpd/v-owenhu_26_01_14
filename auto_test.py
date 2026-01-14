import os
import sys
import subprocess
import datetime

LOG_DIR = os.path.join('logs')
LOG_FILE = os.path.join(LOG_DIR, 'test_run.log')

os.makedirs(LOG_DIR, exist_ok=True)


def timestamp():
    return datetime.datetime.utcnow().isoformat() + 'Z'


def run_test_for(file_path):
    system = os.name
    if os.name == 'nt':
        cmd = ['cmd', '/c', 'run_test.bat', file_path]
    else:
        cmd = ['bash', 'run_test.sh', file_path]
    p = subprocess.run(cmd, capture_output=True, text=True)
    out = p.stdout + p.stderr
    return p.returncode, out


def log(msg):
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp()}] {msg}\n")


if __name__ == '__main__':
    # Ensure fresh log
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write(f"Test run started at {timestamp()}\n")

    results = {}
    for fname in ['input_backup.py', 'input.py']:
        log(f"Starting test for {fname}")
        rc, out = run_test_for(fname)
        log(f"Output for {fname}:\n{out}")
        log(f"Exit code for {fname}: {rc}")
        results[fname] = rc

    # Determine overall status: input_backup.py should fail (rc!=0), input.py should pass (rc==0)
    backup_rc = results.get('input_backup.py')
    fixed_rc = results.get('input.py')
    success = (backup_rc != 0) and (fixed_rc == 0)
    final_status = 'TEST PASSED' if success else 'TEST FAILED'
    log(final_status)
    print(final_status)
    sys.exit(0 if success else 2)
