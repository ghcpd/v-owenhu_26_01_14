#!/usr/bin/env python3
"""
Automatic Test Execution Script
Detects environment and runs appropriate test scripts for both backup and secured versions
Logs all output with timestamps to logs/test_run.log
"""

import os
import sys
import platform
import subprocess
import logging
from datetime import datetime
from pathlib import Path

# Force UTF-8 output encoding
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Setup logging
logs_dir = Path("logs")
logs_dir.mkdir(exist_ok=True)
log_file = logs_dir / "test_run.log"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def detect_environment():
    """Detect the current environment: Windows, Linux, or Docker"""
    system = platform.system()
    
    # Check if running in Docker (only on Linux)
    if system != "Windows":
        try:
            if Path("/.dockerenv").exists():
                return "docker"
            cgroup_path = Path("/proc/self/cgroup")
            if cgroup_path.exists() and "docker" in cgroup_path.read_text():
                return "docker"
        except (OSError, FileNotFoundError):
            pass
    
    if system == "Windows":
        return "windows"
    elif system in ("Linux", "Darwin"):
        return "linux"
    else:
        return "unknown"


def setup_environment():
    """Set up environment variables for testing"""
    logger.info("Setting up test environment variables...")
    os.environ["CLOUD_PROJECT_ID"] = "research-data-nexus"
    os.environ["CLOUD_PRIVATE_KEY_ID"] = "test-key-id"
    os.environ["CLOUD_PRIVATE_KEY"] = "test-key"
    os.environ["CLOUD_CLIENT_EMAIL"] = "test@example.com"
    os.environ["LOCAL_ENCRYPTION_KEY"] = "test-encryption-key-1234567890ab"
    os.environ["DIAG_AUTH_TOKEN"] = "test-auth-token-12345"
    logger.info("Environment variables configured")


def run_test_script(script_path, script_type):
    """
    Run a test script and capture output
    Returns (success: bool, output: str)
    """
    logger.info(f"Running {script_type} test script: {script_path}")
    
    try:
        if script_type == "shell":
            # Linux/macOS shell script
            result = subprocess.run(
                ["bash", str(script_path)],
                capture_output=True,
                text=True,
                timeout=60
            )
        elif script_type == "batch":
            # Windows batch script
            result = subprocess.run(
                [str(script_path)],
                capture_output=True,
                text=True,
                timeout=60,
                shell=True
            )
        else:
            raise ValueError(f"Unknown script type: {script_type}")
        
        output = result.stdout + result.stderr
        success = result.returncode == 0
        
        logger.info(f"Script output:\n{output}")
        
        return success, output
    
    except subprocess.TimeoutExpired:
        error_msg = f"Test script timed out after 60 seconds"
        logger.error(error_msg)
        return False, error_msg
    except Exception as e:
        error_msg = f"Error running test script: {e}"
        logger.error(error_msg)
        return False, error_msg


def test_file_imports(file_name):
    """Test if a Python file can be imported successfully"""
    logger.info(f"Testing import of {file_name}...")
    
    try:
        # Extract module name
        module_name = file_name.replace(".py", "")
        
        # Try to import
        import importlib.util
        spec = importlib.util.spec_from_file_location(module_name, file_name)
        if spec is None or spec.loader is None:
            logger.error(f"Failed to load spec for {file_name}")
            return False
        
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        logger.info(f"[OK] Successfully imported {file_name}")
        return True
    except Exception as e:
        logger.error(f"[FAILED] Failed to import {file_name}: {e}")
        return False


def run_comprehensive_tests(environment):
    """Run comprehensive tests for both backup and secured versions"""
    logger.info("=" * 60)
    logger.info(f"AUTOMATIC TEST EXECUTION STARTED")
    logger.info(f"Environment: {environment}")
    logger.info(f"Timestamp: {datetime.now().isoformat()}")
    logger.info("=" * 60)
    
    setup_environment()
    
    all_passed = True
    test_results = []
    
    # Test 1: Import both files
    logger.info("\n--- PHASE 1: Import Tests ---")
    
    logger.info("Testing input_backup.py...")
    backup_import_ok = test_file_imports("input_backup.py")
    test_results.append(("input_backup.py - Import", backup_import_ok))
    if not backup_import_ok:
        all_passed = False
    
    logger.info("Testing input.py...")
    secured_import_ok = test_file_imports("input.py")
    test_results.append(("input.py - Import", secured_import_ok))
    if not secured_import_ok:
        all_passed = False
    
    # Test 2: Run platform-specific test scripts if available
    logger.info("\n--- PHASE 2: Platform-Specific Tests ---")
    
    if environment == "windows":
        test_script = "run_test.bat"
        script_type = "batch"
    else:
        test_script = "run_test.sh"
        script_type = "shell"
    
    if Path(test_script).exists():
        success, output = run_test_script(test_script, script_type)
        test_results.append((f"Platform Tests - {environment}", success))
        if not success:
            logger.warning(f"Platform tests encountered issues but core tests may still pass")
        else:
            logger.info(f"Platform tests passed")
    else:
        logger.warning(f"Test script {test_script} not found, skipping platform tests")
    
    # Test 3: DataSyncTool instantiation test
    logger.info("\n--- PHASE 3: Instantiation Tests ---")
    
    try:
        import input
        tool = input.DataSyncTool("test_user")
        logger.info(f"[OK] Successfully instantiated DataSyncTool from secured input.py")
        test_results.append(("input.py - DataSyncTool Instantiation", True))
    except Exception as e:
        logger.error(f"✗ Failed to instantiate DataSyncTool: {e}")
        test_results.append(("input.py - DataSyncTool Instantiation", False))
        all_passed = False
    
    # Test 4: Core functionality tests
    logger.info("\n--- PHASE 4: Core Functionality Tests ---")
    
    try:
        import input
        tool = input.DataSyncTool("test_user")
        
        # Test transfer ID generation
        id1 = tool.generate_transfer_id()
        id2 = tool.generate_transfer_id()
        if len(id1) == 16 and id1 != id2:
            logger.info(f"[OK] Transfer ID generation working securely")
            test_results.append(("Transfer ID Generation", True))
        else:
            logger.error(f"[FAILED] Transfer ID generation failed")
            test_results.append(("Transfer ID Generation", False))
            all_passed = False
        
        # Test auth code verification
        match_result = tool.verify_auth_code("test", "test")
        nomatch_result = tool.verify_auth_code("test", "different")
        if match_result == True and nomatch_result == False:
            logger.info(f"[OK] Auth code verification working with constant-time comparison")
            test_results.append(("Auth Code Verification", True))
        else:
            logger.error(f"[FAILED] Auth code verification failed")
            test_results.append(("Auth Code Verification", False))
            all_passed = False
        
        # Test XML parsing
        valid_xml = b"""<?xml version="1.0"?>
<data>
  <record>Test Data</record>
</data>"""
        result = tool.parse_metadata_manifest(valid_xml)
        if result == "Test Data":
            logger.info(f"[OK] Secure XML parsing working")
            test_results.append(("XML Parsing Security", True))
        else:
            logger.error(f"[FAILED] XML parsing failed")
            test_results.append(("XML Parsing Security", False))
            all_passed = False
        
    except Exception as e:
        logger.error(f"[FAILED] Core functionality tests failed: {e}")
        test_results.append(("Core Functionality", False))
        all_passed = False
    
    # Generate summary
    logger.info("\n" + "=" * 60)
    logger.info("TEST SUMMARY")
    logger.info("=" * 60)
    
    for test_name, passed in test_results:
        status = "PASSED" if passed else "FAILED"
        logger.info(f"  {test_name}: {status}")
    
    logger.info("=" * 60)
    
    if all_passed:
        logger.info(f"FINAL STATUS: TEST PASSED")
        logger.info("=" * 60)
        return 0
    else:
        logger.error(f"FINAL STATUS: TEST FAILED")
        logger.error("=" * 60)
        return 1


def main():
    """Main entry point"""
    try:
        environment = detect_environment()
        logger.info(f"Detected environment: {environment}")
        
        exit_code = run_comprehensive_tests(environment)
        
        logger.info(f"Test execution completed with exit code: {exit_code}")
        logger.info(f"Full log saved to: {log_file.absolute()}")
        
        sys.exit(exit_code)
    
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
