@echo off
setlocal enabledelayedexpansion
if "%1"=="" (
  set FILE=input.py
) else (
  set FILE=%1
)
if exist ".venv\Scripts\python.exe" (
  set PY=.venv\Scripts\python.exe
) else (
  set PY=python
)
%PY% -u test_runner.py %FILE%
