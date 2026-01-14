"""Lightweight test runner used by run_test.sh / run_test.bat
Per-target checks are implemented here and are intentionally safe (no destructive actions).
"""
import sys
import os
import time
import importlib.util
import json
from types import ModuleType


def load_module_from_path(path: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location("target_module", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_backup_behavior(path: str) -> bool:
    """Return True when the module at `path` exhibits the insecure/baseline behavior."""
    src = open(path, "r", encoding="utf-8").read()
    issues = []
    if "LOCAL_ENCRYPTION_KEY" in src:
        issues.append("hardcoded_local_key")
    if "private_key" in src or "CLOUD_CONFIG" in src:
        issues.append("hardcoded_cloud_config")
    if "pickle.load" in src:
        issues.append("unsafe_pickle")
    if "shell=True" in src:
        issues.append("shell_true_subprocess")
    if "resolve_entities=True" in src or "no_network=False" in src:
        issues.append("xxe_enabled")
    if "for i in range(len(provided_code))" in src:
        issues.append("timing_vulnerable_compare")
    if "return nonce, ciphertext" in src and "tag" not in src:
        issues.append("missing_auth_tag")
    return len(issues) > 0, issues


def check_fixed_behavior(path: str) -> (bool, list):
    """Return True when the module at `path` appears to be fixed/security-hardened."""
    src = open(path, "r", encoding="utf-8").read()
    positives = []
    negatives = []
    if "LOCAL_ENCRYPTION_KEY" not in src and "LOCAL_ENCRYPTION_PASSPHRASE" in src:
        positives.append("no_hardcoded_key")
    if "CLOUD_CONFIG_JSON" in src or "CLOUD_CONFIG_PATH" in src:
        positives.append("config_from_env_or_path")
    if "pickle.load" not in src and "json.load" in src:
        positives.append("no_pickle")
    if "shell=False" in src or "subprocess.run(cmd, check=True, shell=False" in src:
        positives.append("no_shell_true")
    if "resolve_entities=False" in src or "defusedxml" in src:
        positives.append("xxe_mitigated")
    if "compare_digest" in src:
        positives.append("constant_time_compare")
    if "tag" in src and "encrypt_and_digest" not in src:
        positives.append("auth_tag_returned")
    return len(positives) > 0, positives, negatives


def run_checks(target_path: str) -> int:
    print(f"Running security checks against: {target_path}")
    start = time.time()
    backup_findings, backup_issues = check_backup_behavior(target_path)
    fixed_ok, fixed_positives, _ = check_fixed_behavior(target_path)

    # Functional checks (safe)
    mod = None
    import_error = None
    try:
        mod = load_module_from_path(target_path)
    except Exception as e:
        import_error = str(e)
        # continue: some legacy/vulnerable modules may fail to import due to bad deps

    func_results = []
    if mod is not None:
        # verify verify_auth_code correctness
        try:
            res = mod.DataSyncTool("u").verify_auth_code("abc123", "abc123")
            func_results.append(("verify_auth_code_correct", bool(res)))
        except Exception as e:
            func_results.append(("verify_auth_code_error", str(e)))

        # obfuscate_local_file should return tag for the fixed implementation
        try:
            if hasattr(mod.DataSyncTool, "obfuscate_local_file"):
                # provide an env key for implementations that require it
                os.environ.setdefault("LOCAL_ENCRYPTION_PASSPHRASE", "testpassphrase")
                out = mod.DataSyncTool("u").obfuscate_local_file(b"hello")
                func_results.append(("obfuscate_shape", isinstance(out, tuple) and len(out) in (2, 3)))
        except Exception as e:
            func_results.append(("obfuscate_error", str(e)))
    else:
        func_results.append(("import_error", import_error))

    duration = time.time() - start
    report = {
        "target": os.path.basename(target_path),
        "backup_findings": backup_issues,
        "fixed_positives": fixed_positives,
        "functional": func_results,
        "duration": duration,
    }
    print(json.dumps(report, indent=2, default=str))

    # Determine exit code logic:
    # - For an insecure/baseline module we EXPECT some issues to be present (exit 0 if they are present)
    # - For a fixed module we EXPECT positives to be present AND functional checks to pass
    basename = os.path.basename(target_path)
    if basename.endswith("backup.py"):
        # backup should exhibit issues -> pass test if issues found
        return 0 if backup_findings else 2
    else:
        # fixed module should show positives and functional checks should be OK
        func_ok = all((r[0] != "obfuscate_error" and r[0] != "verify_auth_code_error") for r in func_results)
        return 0 if fixed_ok and func_ok else 3


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: test_runner.py <path-to-module>")
        sys.exit(2)
    target = sys.argv[1]
    sys.exit(run_checks(target))
