#!/bin/sh
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then exec python3 panel/server.py; fi
if command -v python >/dev/null 2>&1; then exec python panel/server.py; fi
echo "Python 3 was not found. Install it from https://www.python.org/downloads/ and run ./start.sh again."
exit 1
