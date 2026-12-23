"""One-command check (the pre-commit hook runs it). Exit code gates the commit; add each phase's checks to STEPS."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = (["-m", "unittest", "discover", "-s", "tests", "-t", "."], ["tools/batches.py", "check"])

for step in STEPS:
    r = subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT)
    if r.returncode:
        sys.exit(r.returncode)
