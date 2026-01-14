import sys
import os
import pickle
import tempfile
import inspect
import subprocess

WORKDIR = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, WORKDIR)

import time

def test_restore_session_allows_pickle(module):
    # create a harmless pickle file
    data = {"ok": True}
    pfile = tempfile.NamedTemporaryFile(delete=False)
    pfile.close()
    with open(pfile.name, 'wb') as f:
        pickle.dump(data, f)

    try:
        res = module.DataSyncTool('u').restore_session(pfile.name)
        return (res == data, f"restore_session returned {res}")
    except Exception as e:
        return (False, f"exception: {e}")
    finally:
        os.unlink(pfile.name)


def test_restore_session_rejects_pickle(module):
    # The secure implementation should reject pickle files
    data = {"ok": True}
    pfile = tempfile.NamedTemporaryFile(delete=False)
    pfile.close()
    with open(pfile.name, 'wb') as f:
        pickle.dump(data, f)

    try:
        try:
            module.DataSyncTool('u').restore_session(pfile.name)
            return (False, "expected rejection of pickle but call succeeded")
        except ValueError:
            return (True, "pickle rejected as expected")
        except Exception as e:
            return (False, f"unexpected exception type: {e}")
    finally:
        os.unlink(pfile.name)


def test_xxe_behavior(module):
    # create a temp file with secret content
    tf = tempfile.NamedTemporaryFile(delete=False)
    tf.write(b"SECRET-XXE-CONTENT")
    tf.close()
    # on Windows lxml expects a plain path for SYSTEM identifiers, on POSIX use file:// URI
    if os.name == 'nt':
        system_ref = tf.name.replace('\\', '/')
    else:
        system_ref = f"file://{tf.name}"
    xml = f'<!DOCTYPE root [<!ENTITY xxe SYSTEM "{system_ref}">]><root><record>&xxe;</record></root>'
    try:
        res = module.DataSyncTool('u').parse_metadata_manifest(xml)
        os.unlink(tf.name)
        return (res, res == "SECRET-XXE-CONTENT")
    except Exception as e:
        os.unlink(tf.name)
        return (str(e), False)


def test_obfuscate_requires_env(module):
    # secure module should require env var; insecure may succeed
    try:
        tool = module.DataSyncTool('u')
        try:
            out = tool.obfuscate_local_file(b"hello")
            return (True, f"returned {len(out)} values")
        except Exception as e:
            return (False, f"exception: {e}")
    except Exception as e:
        return (False, f"init error: {e}")


def test_verify_auth_source(module):
    src = inspect.getsource(module.DataSyncTool.verify_auth_code)
    uses_compare = 'compare_digest' in src
    return (uses_compare, 'uses compare_digest' if uses_compare else 'no compare_digest')


def test_execute_hook_uses_shell(module):
    src = inspect.getsource(module.DataSyncTool.execute_backup_hook)
    for line in src.splitlines():
        if 'subprocess.run' in line:
            return ('shell=True' in line, line.strip())
    return (False, 'no subprocess.run found')


def run_all_for(module_name):
    module = __import__(module_name)
    results = []

    is_fixed = (module_name == 'input')

    # restore_session expectations
    ok_allow, msg_allow = test_restore_session_allows_pickle(module)
    expected_allow = not is_fixed  # vulnerable (backup) should allow pickle; fixed should not
    results.append((f"{module_name}.restore_session_allows_pickle", ok_allow == expected_allow, msg_allow))

    ok_reject, msg_reject = test_restore_session_rejects_pickle(module)
    expected_reject = is_fixed  # fixed should reject pickle
    results.append((f"{module_name}.restore_session_rejects_pickle", ok_reject == expected_reject, msg_reject))

    # XXE test: vulnerable should return file content; fixed should not
    xxe_res, xxe_ok = test_xxe_behavior(module)
    results.append((f"{module_name}.parse_metadata_manifest_xxe_return", xxe_ok == (not is_fixed), xxe_res))

    # obfuscate behavior: backup should succeed without env; fixed should raise unless env set
    obf_ok, obf_msg = test_obfuscate_requires_env(module)
    results.append((f"{module_name}.obfuscate_local_file_behavior", obf_ok == (not is_fixed), obf_msg))

    # verify_auth_code source check: fixed must use compare_digest; backup must not
    v_ok, v_msg = test_verify_auth_source(module)
    results.append((f"{module_name}.verify_auth_code_constant_time_check", v_ok == is_fixed, v_msg))

    # execute_backup_hook source check: backup should have shell=True; fixed should not
    e_has_shell, e_msg = test_execute_hook_uses_shell(module)
    results.append((f"{module_name}.execute_backup_hook_shell_check", e_has_shell == (not is_fixed), e_msg))

    return results


def main():
    target = None
    if len(sys.argv) > 1:
        target = sys.argv[1]

    modules = ["input_backup", "input"] if target is None else [target]

    overall_ok = True
    for mod in modules:
        print(f"\n--- Running checks for: {mod} ---")
        results = run_all_for(mod)
        for name, ok, msg in results:
            status = "PASS" if ok else "FAIL"
            print(f"{name}: {status} -- {msg}")
            if not ok:
                overall_ok = False

    if overall_ok:
        print("\nAll checks passed")
        sys.exit(0)
    else:
        print("\nSome checks failed")
        sys.exit(2)

if __name__ == '__main__':
    main()
