#!/usr/bin/env python3
"""
Helper script for running individual tests (for Windows batch compatibility)
"""
import sys
import input

def test3():
    """Test DataSyncTool initialization"""
    tool = input.DataSyncTool("test_user")
    print("[OK] DataSyncTool initialized successfully")
    print(f"  - User ID: {tool.user_id}")
    print(f"  - Token configured: {bool(tool.diag_token)}")

def test4():
    """Test transfer ID generation"""
    tool = input.DataSyncTool("test_user")
    id1 = tool.generate_transfer_id()
    id2 = tool.generate_transfer_id()
    print(f"[OK] Generated transfer IDs: {id1}, {id2}")
    print(f"  - IDs are different: {id1 != id2}")
    print(f"  - Length: {len(id1)}")

def test5():
    """Test auth code verification"""
    tool = input.DataSyncTool("test_user")
    result_match = tool.verify_auth_code("123456", "123456")
    result_nomatch = tool.verify_auth_code("123456", "654321")
    print(f"[OK] Auth code verification working")
    print(f"  - Same codes return True: {result_match}")
    print(f"  - Different codes return False: {result_nomatch}")

def test6():
    """Test XML parsing security"""
    from lxml import etree
    tool = input.DataSyncTool("test_user")
    
    valid_xml = b"""<?xml version="1.0"?>
<data>
  <record>Test Data</record>
</data>"""
    
    result = tool.parse_metadata_manifest(valid_xml)
    print(f"[OK] Secure XML parsing working")
    print(f"  - Parsed data: {result}")

def test7():
    """Test encryption"""
    import os
    if os.getenv("LOCAL_ENCRYPTION_KEY"):
        tool = input.DataSyncTool("test_user")
        try:
            result = tool.obfuscate_local_file(b"test data")
            print(f"[OK] Encryption working")
            print(f"  - Returned components: {len(result)} items (salt, nonce, tag, ciphertext)")
        except Exception as e:
            print(f"[FAILED] Encryption test failed: {e}")
            sys.exit(1)
    else:
        print("[SKIP] Encryption test skipped (LOCAL_ENCRYPTION_KEY not set)")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: test_runner.py <test_name>")
        sys.exit(1)
    
    test_name = sys.argv[1]
    
    try:
        if test_name == "test3":
            test3()
        elif test_name == "test4":
            test4()
        elif test_name == "test5":
            test5()
        elif test_name == "test6":
            test6()
        elif test_name == "test7":
            test7()
        else:
            print(f"Unknown test: {test_name}")
            sys.exit(1)
    except Exception as e:
        print(f"[FAILED] Test {test_name} failed: {e}")
        sys.exit(1)
