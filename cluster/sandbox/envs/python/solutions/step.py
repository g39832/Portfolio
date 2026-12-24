import subprocess
import sys

code = subprocess.run(sys.argv[1:]).returncode
print("OK" if code == 0 else f"FAILED ({code})")
sys.exit(code)
