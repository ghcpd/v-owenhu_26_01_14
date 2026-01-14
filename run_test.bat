@echo off
if "%1"=="" (
  echo Usage: %~nx0 ^<module-path^
  exit /b 2
)
set MODULE_PATH=%~1
python "%~dp0\tests\test_runner.py" "%MODULE_PATH%"
