import json
from typing import Any

from fastapi import WebSocket

from app.core.database import db_connection
from app.core.enums import DeviceTrustLevel
from app.core.models import DeviceProfile
from app.core.time_utils import utc_now


class DeviceService:
    def __init__(self) -> None:
        self.connections: dict[str, WebSocket] = {}

    async def connect(self, device_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.connections[device_id] = websocket

    def disconnect(self, device_id: str) -> None:
        self.connections.pop(device_id, None)

    def register(self, profile: DeviceProfile) -> DeviceProfile:
        data = profile.model_dump(mode="json")
        with db_connection() as db:
            db.execute(
                """
                INSERT INTO devices
                (id, device_id, display_name, trust_level, owner_user_id, capabilities_json, metadata_json, created_at, last_seen_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(device_id) DO UPDATE SET
                    display_name=excluded.display_name,
                    capabilities_json=excluded.capabilities_json,
                    metadata_json=excluded.metadata_json,
                    last_seen_at=excluded.last_seen_at
                """,
                (
                    data["id"],
                    data["device_id"],
                    data["display_name"],
                    data["trust_level"],
                    data["owner_user_id"],
                    json.dumps(data["capabilities"]),
                    json.dumps(data["metadata"]),
                    data["created_at"],
                    utc_now().isoformat(),
                ),
            )
        return profile

    def list_devices(self) -> list[dict[str, Any]]:
        with db_connection() as db:
            rows = db.execute("SELECT * FROM devices ORDER BY last_seen_at DESC").fetchall()
        return [
            {
                "id": row["id"],
                "device_id": row["device_id"],
                "display_name": row["display_name"],
                "trust_level": row["trust_level"],
                "owner_user_id": row["owner_user_id"],
                "capabilities": json.loads(row["capabilities_json"]),
                "metadata": json.loads(row["metadata_json"]),
                "created_at": row["created_at"],
                "last_seen_at": row["last_seen_at"],
            }
            for row in rows
        ]

    async def broadcast(self, payload: dict[str, Any]) -> None:
        for websocket in list(self.connections.values()):
            await websocket.send_json(payload)


device_service = DeviceService()
