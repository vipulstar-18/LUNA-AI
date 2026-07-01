# LUNA

LUNA is a local-first personal Agentic AI assistant core. It uses FastAPI, Pydantic v2, SQLite, a local Ollama adapter, permissioned tools, inspectable memories, audit logging, WebSocket device sync, and a no-CDN local dashboard.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
./scripts/run_dev.sh
```

Open `http://127.0.0.1:8000`.

## Endpoints

- `GET /health` returns service health.
- `GET /identity` returns the assistant name and wake word.
- `POST /api/commands` safety-checks and plans a user command.
- `GET/POST/DELETE /api/memories` manages inspectable local memories.
- `GET /api/audit` shows audit events.
- `GET /api/tools` lists registered tools.
- `POST /api/tools/execute` executes permissioned tools.
- `GET /api/confirmations` lists sensitive actions awaiting confirmation.
- `GET/POST /api/devices` manages trusted device profiles.
- `WS /api/devices/ws/{device_id}` supports cross-device sync.
- `GET /api/voice/status` exposes wake word and voice adapter status.
- `GET /api/modules` lists advanced module readiness.

## Safety Baseline

- Wake word is configured as `LUNA`.
- No hidden camera or microphone behavior is implemented.
- No messages are sent by tools; communication starts as drafts.
- Purchases, payments, financial actions, deletes, and other sensitive actions require confirmation.
- Defensive cybersecurity only.
- Every tool execution request and result is audit logged.
- Memories are local SQLite rows that can be inspected and deleted.

## Tests

```bash
pytest
```
