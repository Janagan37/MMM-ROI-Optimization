#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d backend/.venv ] || uv venv -p 3.11 backend/.venv
(cd backend && uv pip install -p .venv/bin/python -r requirements.txt)
(cd frontend && npm install)
scripts/db.sh start
(cd backend && .venv/bin/python -m app.pipeline all && .venv/bin/python -W ignore -m app.report)
