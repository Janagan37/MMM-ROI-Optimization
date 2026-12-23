#!/usr/bin/env bash
# Start database, API and dashboard. Ctrl+C stops the API and dashboard.
set -euo pipefail
cd "$(dirname "$0")/.."
scripts/db.sh start
(cd backend && exec .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000) &
API=$!
trap 'kill "$API" 2>/dev/null || true' EXIT
cd frontend && npm run dev
