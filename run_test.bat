@echo off
python -m pip install --upgrade -r requirements.txt >nul 2>&1
python tests\test_runner.py %*
if %ERRORLEVEL% EQU 0 (
  exit /b 0
) else (
  exit /b %ERRORLEVEL%
)
