#!/bin/sh
# One command: install, build the UI and serve on http://127.0.0.1:8000
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -q -r requirements.txt
(cd frontend && npm ci --silent && npm run build) || echo "UI build failed (needs Node 22): serving the classic page"
HOST=127.0.0.1 exec sh start.sh
