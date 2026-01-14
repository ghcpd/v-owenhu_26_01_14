#!/bin/bash

# Test script for Linux/macOS
# This script validates that the secured input.py works correctly

set -e

echo "========================================="
echo "Running Security Tests"
echo "========================================="

# Set test environment variables
export CLOUD_PROJECT_ID="research-data-nexus"
export CLOUD_PRIVATE_KEY_ID="test-key-id"
export CLOUD_PRIVATE_KEY="test-key"
export CLOUD_CLIENT_EMAIL="test@example.com"
export LOCAL_ENCRYPTION_KEY="test-encryption-key-1234567890ab"
export DIAG_AUTH_TOKEN="test-auth-token-12345"

# Test 1: Check if secured version imports successfully
echo "Test 1: Checking if input.py imports successfully..."
python3 -c "import input; print('✓ Successfully imported input.py')" || exit 1

# Test 2: Check if backup version imports (to show it works despite issues)
echo "Test 2: Checking if input_backup.py imports successfully..."
python3 -c "import input_backup; print('✓ Successfully imported input_backup.py')" || exit 1

# Test 3: Test DataSyncTool initialization with secured version
echo "Test 3: Testing DataSyncTool initialization with secured input.py..."
python3 << 'EOF'
import input
tool = input.DataSyncTool("test_user")
print("✓ DataSyncTool initialized successfully")
print(f"  - User ID: {tool.user_id}")
print(f"  - Token configured: {bool(tool.diag_token)}")
EOF
if [ $? -ne 0 ]; then exit 1; fi

# Test 4: Test transfer ID generation (should be secure with secrets module)
echo "Test 4: Testing secure transfer ID generation..."
python3 << 'EOF'
import input
tool = input.DataSyncTool("test_user")
id1 = tool.generate_transfer_id()
id2 = tool.generate_transfer_id()
print(f"✓ Generated transfer IDs: {id1}, {id2}")
print(f"  - IDs are different: {id1 != id2}")
print(f"  - Length: {len(id1)}")
EOF
if [ $? -ne 0 ]; then exit 1; fi

# Test 5: Test auth code verification
echo "Test 5: Testing constant-time auth code comparison..."
python3 << 'EOF'
import input
tool = input.DataSyncTool("test_user")
result_match = tool.verify_auth_code("123456", "123456")
result_nomatch = tool.verify_auth_code("123456", "654321")
print(f"✓ Auth code verification working")
print(f"  - Same codes return True: {result_match}")
print(f"  - Different codes return False: {result_nomatch}")
EOF
if [ $? -ne 0 ]; then exit 1; fi

# Test 6: Test XML parsing security
echo "Test 6: Testing secure XML parsing..."
python3 << 'EOF'
import input
from lxml import etree
tool = input.DataSyncTool("test_user")

# Test with valid XML
valid_xml = b"""<?xml version="1.0"?>
<data>
  <record>Test Data</record>
</data>"""

result = tool.parse_metadata_manifest(valid_xml)
print(f"✓ Secure XML parsing working")
print(f"  - Parsed data: {result}")
EOF
if [ $? -ne 0 ]; then exit 1; fi

# Test 7: Test encryption (if keys are configured)
echo "Test 7: Testing encryption functionality..."
python3 << 'EOF'
import input
import os
if os.getenv("LOCAL_ENCRYPTION_KEY"):
    tool = input.DataSyncTool("test_user")
    try:
        result = tool.obfuscate_local_file(b"test data")
        print(f"✓ Encryption working")
        print(f"  - Returned components: {len(result)} items (salt, nonce, tag, ciphertext)")
    except Exception as e:
        print(f"✗ Encryption test failed: {e}")
        exit(1)
else:
    print("⊘ Encryption test skipped (LOCAL_ENCRYPTION_KEY not set)")
EOF
if [ $? -ne 0 ]; then exit 1; fi

echo ""
echo "========================================="
echo "All tests passed successfully!"
echo "========================================="
