# LUNA Device Agents

Device agents connect to `ws://127.0.0.1:8000/api/devices/ws/{device_id}` and must use official OS APIs for local capabilities.

Rules:
- No hidden microphone or camera capture.
- No OS permission bypass.
- Sensitive actions require confirmation from the LUNA core.
- Every message is audit logged by the core service.
