import os
import sys
import subprocess
import datetime

LOG_DIR = os.path.join("logs")
LOG_FILE = os.path.join(LOG_DIR, "test_run.log")

os.makedirs(LOG_DIR, exist_ok=True)


def ts() -> str:
    return datetime.datetime.utcnow().isoformat() + "Z"


def append_log(text: str) -> None:
    with open(LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(text + "\n")


def run_command(cmd, env=None, shell=False):
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, shell=shell, text=True)
    return proc.returncode, proc.stdout


def detect_environment():
    if os.name == "nt":
        return "windows"
    # crude docker detection
    if os.path.exists("/.dockerenv") or os.getenv("IS_DOCKER"):
        return "docker"
    return "linux"


def main():
    env_name = detect_environment()
    append_log(f"{ts()} AUTO_TEST started (detected environment: {env_name})")

    # Run the platform's test script to ensure the bundle works end-to-end
    if env_name == "windows":
        script_cmd = ["cmd.exe", "/c", "run_test.bat"]
    else:
        script_cmd = ["/bin/bash", "run_test.sh"]

    append_log(f"{ts()} Running platform test script: {' '.join(script_cmd)}")
    code, out = run_command(script_cmd)
    append_log(f"{ts()} Platform script exit code: {code}")
    append_log(out.strip())

    # Now run per-module tests for detailed per-file logs
    overall_success = True
    for module in ("input_backup.py", "input.py"):
        append_log(f"{ts()} Running tests for: {module}")
        # Use the same Python interpreter
        cmd = [sys.executable, "-u", "test_runner.py", module]
        # Ensure test environment variables are present for encryption and sync
        test_env = os.environ.copy()
        test_env.setdefault("LOCAL_ENCRYPTION_PASSPHRASE", "test-passphrase")
        test_env.setdefault("CLOUD_PROJECT_ID", "test-project")
        test_env.setdefault("DIAG_TOKEN", "diag-token-sample")

        code, out = run_command(cmd, env=test_env)
        append_log(f"{ts()} -> exit {code}")
        append_log(out.strip())

        status = "TEST PASSED" if code == 0 else "TEST FAILED"
        append_log(f"{ts()} {module} {status}")
        overall_success = overall_success and (code == 0)

    final_status = "TEST PASSED" if overall_success else "TEST FAILED"
    append_log(f"{ts()} FINAL STATUS: {final_status}")

    print(final_status)
    sys.exit(0 if overall_success else 2)


if __name__ == "__main__":
    main()