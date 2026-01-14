# Convenience script to run both tests quickly (not used by auto_test)
import subprocess, sys
print('Backup test:')
subprocess.run([sys.executable, 'tests/test_runner.py', 'input_backup.py'])
print('\nFixed test:')
subprocess.run([sys.executable, 'tests/test_runner.py', 'input.py'])
