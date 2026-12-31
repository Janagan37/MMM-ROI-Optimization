#!/usr/bin/env bash
# One command that says whether the app still works: tests, build, then page checks.
# The page checks need the API (port 8000) and the dashboard (port 5173) running.
set -euo pipefail
cd "$(dirname "$0")/.."
(cd backend && .venv/bin/pytest -q)
(cd frontend && npm run build >/dev/null && echo "build ok" && node e2e/check.mjs)
