#!/usr/bin/env python3
"""Single entry point: validate data -> run tests -> build. Stops at the first failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STEPS = [
    ("1/3 Validating data", [sys.executable, "build.py", "--validate-only"]),
    ("2/3 Running tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]),
    ("3/3 Building site", [sys.executable, "build.py"]),
]

for label, cmd in STEPS:
    print(f"\n== {label} ==", flush=True)
    if subprocess.run(cmd, cwd=ROOT).returncode != 0:
        print(f"\nStopped: step '{label}' failed. dist/ was not (re)built.", file=sys.stderr)
        sys.exit(1)

print("\nDone. Preview: python -m http.server 8000 --directory dist  ->  http://localhost:8000")
