#!/bin/bash

echo "Testing input_backup.py"
if python3 input_backup.py; then
    echo "input_backup.py: PASSED"
else
    echo "input_backup.py: FAILED"
fi

echo "Testing input.py"
if python3 input.py; then
    echo "input.py: PASSED"
else
    echo "input.py: FAILED"
fi