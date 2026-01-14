@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

echo =========================================
echo Running Security Tests
echo =========================================

REM Set test environment variables
set CLOUD_PROJECT_ID=research-data-nexus
set CLOUD_PRIVATE_KEY_ID=test-key-id
set CLOUD_PRIVATE_KEY=test-key
set CLOUD_CLIENT_EMAIL=test@example.com
set LOCAL_ENCRYPTION_KEY=test-encryption-key-1234567890ab
set DIAG_AUTH_TOKEN=test-auth-token-12345

REM Test 1: Check if secured version imports successfully
echo Test 1: Checking if input.py imports successfully...
python -c "import input; print('[OK] Successfully imported input.py')"
if errorlevel 1 (
    echo [FAILED] Test 1 failed
    exit /b 1
)

REM Test 2: Check if backup version imports
echo Test 2: Checking if input_backup.py imports successfully...
python -c "import input_backup; print('[OK] Successfully imported input_backup.py')"
if errorlevel 1 (
    echo [FAILED] Test 2 failed
    exit /b 1
)

REM Test 3: Test DataSyncTool initialization
echo Test 3: Testing DataSyncTool initialization with secured input.py...
python test_runner.py test3
if errorlevel 1 (
    echo [FAILED] Test 3 failed
    exit /b 1
)

REM Test 4: Test transfer ID generation
echo Test 4: Testing secure transfer ID generation...
python test_runner.py test4
if errorlevel 1 (
    echo [FAILED] Test 4 failed
    exit /b 1
)

REM Test 5: Test auth code verification
echo Test 5: Testing constant-time auth code comparison...
python test_runner.py test5
if errorlevel 1 (
    echo [FAILED] Test 5 failed
    exit /b 1
)

REM Test 6: Test XML parsing security
echo Test 6: Testing secure XML parsing...
python test_runner.py test6
if errorlevel 1 (
    echo [FAILED] Test 6 failed
    exit /b 1
)

REM Test 7: Test encryption
echo Test 7: Testing encryption functionality...
python test_runner.py test7
if errorlevel 1 (
    echo [FAILED] Test 7 failed
    exit /b 1
)

echo.
echo =========================================
echo All tests passed successfully!
echo =========================================
