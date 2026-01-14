import sys
import os
import json
import pickle
import importlib.util
import traceback


def load_module_from_path(path: str):
    name = os.path.splitext(os.path.basename(path))[0]

    # Provide a compatibility alias for packages that import from "Cryptodome" (non-standard)
    # If pycryptodome is installed as `Crypto`, ensure `Cryptodome` is available to the importer.
    if "Cryptodome" not in sys.modules:
        try:
            import Crypto as _crypto  # type: ignore
            sys.modules["Cryptodome"] = _crypto
        except Exception:
            pass

    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_basic_tests(module_path: str) -> bool:
    print(f"\n=== Testing {module_path} ===")
    try:
        mod = load_module_from_path(module_path)
    except Exception:
        print("Failed to import module:\n", traceback.format_exc())
        return False

    results = []

    # Instantiate DataSyncTool
    if not hasattr(mod, "DataSyncTool"):
        print("Module has no DataSyncTool class")
        return False

    tool = mod.DataSyncTool("tester")

    # 1) generate_transfer_id: 16 chars
    try:
        tid = tool.generate_transfer_id()
        ok = isinstance(tid, str) and len(tid) == 16
        print("generate_transfer_id ->", tid)
        results.append(ok)
    except Exception:
        print("generate_transfer_id raised:\n", traceback.format_exc())
        results.append(False)

    # 2) verify_auth_code
    try:
        good = tool.verify_auth_code("abc123", "abc123")
        bad = not tool.verify_auth_code("abc123", "abd123")
        print("verify_auth_code -> good, bad:", good, bad)
        results.append(bool(good and bad))
    except Exception:
        print("verify_auth_code raised:\n", traceback.format_exc())
        results.append(False)

    # 3) parse_metadata_manifest
    xml = "<root><record>VALUE</record></root>"
    try:
        val = tool.parse_metadata_manifest(xml)
        print("parse_metadata_manifest ->", val)
        results.append(val == "VALUE")
    except Exception:
        print("parse_metadata_manifest raised:\n", traceback.format_exc())
        results.append(False)

    # 4) obfuscate_local_file (+ deobfuscate if available)
    payload = b"hello world"
    try:
        enc = tool.obfuscate_local_file(payload)
        print("obfuscate_local_file -> returned", type(enc), "len", len(enc) if hasattr(enc, '__len__') else None)
        # If the module provides deobfuscate_local_file, verify round-trip
        if hasattr(tool, "deobfuscate_local_file"):
            salt, nonce, ciphertext, tag = enc
            dec = tool.deobfuscate_local_file(salt, nonce, ciphertext, tag)
            print("deobfuscate_local_file ->", dec)
            results.append(dec == payload)
        else:
            # For legacy modules that do not expose deobfuscate, just ensure we got bytes back
            results.append(isinstance(enc, tuple) and all(isinstance(x, (bytes, bytearray)) for x in enc))
    except Exception:
        print("obfuscate/deobfuscate raised:\n", traceback.format_exc())
        results.append(False)

    # 5) restore_session behaviour expectations:
    # For the original (input_backup.py) the code used pickle.load (expects .pkl)
    # For the fixed input.py the code accepts JSON only. Tests assert each module behaves as expected.
    tmp_json = "test_session.json"
    tmp_pkl = "test_session.pkl"
    data = {"u": "tester", "ts": 123}
    with open(tmp_json, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    with open(tmp_pkl, "wb") as fh:
        pickle.dump(data, fh)

    try:
        # Determine expected behavior from filename
        base = os.path.basename(module_path)
        if base == "input_backup.py":
            # legacy: should accept pickle, may not accept JSON
            ok_pkl = False
            ok_json = False
            try:
                res = tool.restore_session(tmp_pkl)
                ok_pkl = isinstance(res, dict)
            except Exception:
                ok_pkl = False
            try:
                res = tool.restore_session(tmp_json)
                # legacy code used pickle - this will likely raise or return incorrect result
                ok_json = isinstance(res, dict)
            except Exception:
                ok_json = False
            print("restore_session -> accepts pickle:", ok_pkl, "accepts json:", ok_json)
            results.append(ok_pkl and not ok_json)
        else:
            # fixed: accepts JSON, rejects pickle
            ok_json = False
            ok_pkl = False
            try:
                res = tool.restore_session(tmp_json)
                ok_json = isinstance(res, dict)
            except Exception:
                ok_json = False
            try:
                _ = tool.restore_session(tmp_pkl)
                ok_pkl = True
            except Exception:
                ok_pkl = False
            print("restore_session -> accepts json:", ok_json, "accepts pickle:", ok_pkl)
            results.append(ok_json and not ok_pkl)
    except Exception:
        print("restore_session tests raised:\n", traceback.format_exc())
        results.append(False)
    finally:
        try:
            os.remove(tmp_json)
        except OSError:
            pass
        try:
            os.remove(tmp_pkl)
        except OSError:
            pass

    all_ok = all(results)
    print("=> TEST RESULT for", module_path, ":", "PASS" if all_ok else "FAIL")
    return all_ok


if __name__ == "__main__":
    targets = []
    if len(sys.argv) > 1:
        targets = [sys.argv[1]]
    else:
        targets = ["input_backup.py", "input.py"]

    overall = True
    for t in targets:
        ok = run_basic_tests(t)
        overall = overall and ok

    sys.exit(0 if overall else 2)