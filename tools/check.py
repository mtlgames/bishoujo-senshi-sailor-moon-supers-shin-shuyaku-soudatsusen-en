"""One-command check (the pre-commit hook runs it): every test module, `batches.py lint`, the width gate, docs/polish.md
ticked. They run side by side; the exit code gates the commit."""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [["-m", "unittest", f"tests.{p.stem}"] for p in sorted((ROOT / "tests").glob("test_*.py"))]
if any((ROOT / "rom").glob("*(Track 01).bin")):
    STEPS += [["tools/batches.py", "lint"], ["tools/subs.py", "check"]]
else:       # a clone: the tests skip what needs it by themselves
    print("No Track 01 in rom/: batches.py lint and subs.py check skipped, they read the game's files")


def run(step):
    return subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")


failed = False
with ThreadPoolExecutor(4) as pool:
    for step, r in zip(STEPS, pool.map(run, STEPS)):
        print(f"{' '.join(step)}: {'FAILED' if r.returncode else 'ok'}", flush=True)
        if r.returncode:
            failed = True
            print(r.stdout + r.stderr)
unticked = re.findall(r"^\s*- \[ \].*", (ROOT / "docs/polish.md").read_text(encoding="utf-8"), re.M)
if unticked:
    print("docs/polish.md, not ticked:", *unticked, sep="\n")
sys.exit(failed or bool(unticked))
