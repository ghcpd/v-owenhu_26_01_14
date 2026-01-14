@echo off

echo Testing input_backup.py
python input_backup.py
if %errorlevel% equ 0 (
    echo input_backup.py: PASSED
) else (
    echo input_backup.py: FAILED
)

echo Testing input.py
python input.py
if %errorlevel% equ 0 (
    echo input.py: PASSED
) else (
    echo input.py: FAILED
)