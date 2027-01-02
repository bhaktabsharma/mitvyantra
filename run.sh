#!/bin/sh
# One command: install, build the UI and serve on http://127.0.0.1:8000
set -e
cd "$(dirname "$0")"
.venv/bin/pip --version >/dev/null 2>&1 || { rm -rf .venv; python3 -m venv .venv; }  # rebuild a copied or broken one
. .venv/bin/activate
pip install -q -r requirements.txt
(cd frontend && npm ci --silent && npm run build) || echo "UI build failed (needs Node 22): serving the classic page"
HOST=127.0.0.1 exec sh start.sh
