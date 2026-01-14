import os
import sys
import subprocess
import platform
from datetime import datetime

LOG_DIR = os.path.join(os.path.dirname(__file__), 'logs')
LOG_FILE = os.path.join(LOG_DIR, 'test_run.log')

os.makedirs(LOG_DIR, exist_ok=True)

def timestamp():
    return datetime.utcnow().isoformat() + 'Z'

def run_test_for(target):
    system = platform.system()
    if system == 'Windows':
        cmd = ['cmd', '/c', 'run_test.bat', target]
    else:
        cmd = ['bash', 'run_test.sh', target]

    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    out, _ = proc.communicate()
    rc = proc.returncode
    return rc, out

def log_section(target, rc, out):
    status = 'TEST PASSED' if rc == 0 else 'TEST FAILED'
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp()}] TEST START: {target}\n")
        f.write(out + '\n')
        f.write(f"[{timestamp()}] {target} RESULT: {status} (exit={rc})\n")
        f.write('-' * 80 + '\n')

def main():
    overall_ok = True
    for target in ('input_backup', 'input'):
        rc, out = run_test_for(target)
        log_section(target, rc, out)
        if rc != 0:
            overall_ok = False

    final_status = 'TEST PASSED' if overall_ok else 'TEST FAILED'
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp()}] FINAL STATUS: {final_status}\n")

    print(final_status)
    sys.exit(0 if overall_ok else 2)

if __name__ == '__main__':
    main()
