import os
import subprocess
import platform
from datetime import datetime

def detect_environment():
    if platform.system() == 'Windows':
        return 'windows'
    elif os.path.exists('/.dockerenv'):
        return 'docker'
    else:
        return 'linux'

def run_test_script(env):
    if env == 'windows':
        script = 'run_test.bat'
    else:
        script = './run_test.sh'
    
    try:
        result = subprocess.run(script, shell=True, capture_output=True, text=True)
        return result.stdout + result.stderr, result.returncode == 0
    except Exception as e:
        return str(e), False

def log_test_run(log_file, content):
    with open(log_file, 'a') as f:
        f.write(content + '\n')

def main():
    log_file = 'logs/test_run.log'
    env = detect_environment()
    
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_test_run(log_file, f"[{timestamp}] Starting test run on {env}")
    
    output, success = run_test_script(env)
    
    log_test_run(log_file, f"[{timestamp}] Test output:\n{output}")
    
    status = "TEST PASSED" if success else "TEST FAILED"
    log_test_run(log_file, f"[{timestamp}] {status}")

if __name__ == "__main__":
    main()