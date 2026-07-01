#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON_BIN="${PYTHON_BIN:-python3}"
if [ "${LUNA_RELOAD:-false}" = "true" ]; then
  exec "$PYTHON_BIN" -m uvicorn app.main:app --host 127.0.0.1 --port "${PORT:-8000}" --reload
fi
exec "$PYTHON_BIN" -m uvicorn app.main:app --host 127.0.0.1 --port "${PORT:-8000}"
