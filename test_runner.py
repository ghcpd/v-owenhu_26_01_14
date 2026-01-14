import sys
import os
import re
import importlib.util
import json
from types import ModuleType

VULN_PATTERNS = [
    (re.compile(r"pickle\.load"), "Unsafe deserialization (pickle.load)"),
    (re.compile(r"CLOUD_CONFIG\s*=\s*\{"), "Hardcoded cloud config (secrets in source)"),
    # Match assignment to a literal, not environment variable references
    (re.compile(r"\bLOCAL_ENCRYPTION_KEY\s*=\s*"), "Hardcoded local encryption key"),
    # Detect shell=True passed to subprocess.run specifically
    (re.compile(r"subprocess\.run\([^)]*shell\s*=\s*True"), "Use of shell=True in subprocess (command injection)"),
    (re.compile(r"resolve_entities\s*=\s*True"), "XML parser entity resolution enabled (XXE)"),
    (re.compile(r"for i in range\(len\(provided_code\)\)"), "Naive string comparison loop (timing attack)"),
    (re.compile(r"from\s+Cryptodome\.Cipher"), "Non-standard Crypto import (use pycryptodome 'Crypto' package)"),
    (re.compile(r"DIAG_AUTH_[a-zA-Z0-9_-]+"), "Hardcoded diagnostic token present in source")
]

CHECK_CHARS = set("ABCDEFGHJKLMNPQRSTUVWXYZ23456789")


def check_static(filename: str):
    findings = []
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()
    for pat, msg in VULN_PATTERNS:
        if pat.search(content):
            findings.append(msg)
    return findings, content


def load_module_from_path(path: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location("module_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def functional_tests(path: str):
    # Run some basic functional checks
    mod = load_module_from_path(path)
    failures = []
    try:
        tool = mod.DataSyncTool("tester")
    except Exception as e:
        failures.append(f"Failed to instantiate DataSyncTool: {e}")
        return failures
    # generate_transfer_id
    try:
        tid = tool.generate_transfer_id()
        if not isinstance(tid, str) or len(tid) != 16 or not set(tid).issubset(CHECK_CHARS):
            failures.append("generate_transfer_id returned invalid ID")
    except Exception as e:
        failures.append(f"generate_transfer_id exception: {e}")
    # verify_auth_code
    try:
        ok = tool.verify_auth_code('abc123', 'abc123')
        not_ok = tool.verify_auth_code('abc123', 'abc124')
        if not ok or not (not not_ok):
            failures.append("verify_auth_code behavior incorrect")
    except Exception as e:
        failures.append(f"verify_auth_code exception: {e}")
    # obfuscate_local_file - ensure env var is set for key
    try:
        os.environ.setdefault('LOCAL_ENCRYPTION_KEY', 'test_passphrase')
        nonce, ct, tag = tool.obfuscate_local_file(b'test')
        if not (isinstance(nonce, (bytes, bytearray)) and isinstance(ct, (bytes, bytearray)) and isinstance(tag, (bytes, bytearray))):
            failures.append('obfuscate_local_file returned invalid types')
    except Exception as e:
        failures.append(f"obfuscate_local_file exception: {e}")
    # restore_session - create temporary json file
    try:
        import tempfile
        tf = tempfile.NamedTemporaryFile(delete=False, suffix='.json', mode='w', encoding='utf-8')
        tf.write('{"user":"tester"}')
        tf.close()
        session = tool.restore_session(tf.name)
        os.unlink(tf.name)
        if not isinstance(session, dict) or session.get('user') != 'tester':
            failures.append('restore_session returned unexpected data')
    except Exception as e:
        failures.append(f"restore_session exception: {e}")

    return failures


def main():
    if len(sys.argv) < 2:
        print('Usage: test_runner.py <path-to-input.py>')
        return 2
    path = sys.argv[1]
    findings, content = check_static(path)
    for f in findings:
        print('FINDING:', f)
    failures = functional_tests(path)
    for f in failures:
        print('FAIL:', f)
    # Pass criteria: no static findings and no functional failures
    exit_code = 0 if not findings and not failures else 1
    if exit_code == 0:
        print('SECURE: No issues found')
    else:
        print('INSECURE: Issues found')
    return exit_code


if __name__ == '__main__':
    sys.exit(main())
