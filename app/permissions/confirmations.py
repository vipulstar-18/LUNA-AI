import json

from app.audit.audit_logger import audit_logger
from app.core.database import db_connection
from app.core.enums import ConfirmationStatus
from app.core.models import ConfirmationRequest


class ConfirmationStore:
    def create(self, confirmation: ConfirmationRequest) -> ConfirmationRequest:
        data = confirmation.model_dump(mode="json")
        with db_connection() as db:
            db.execute(
                """
                INSERT INTO confirmations
                (id, prompt, command_id, plan_step_id, risk_level, status, expires_at, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["id"],
                    data["prompt"],
                    data["command_id"],
                    data["plan_step_id"],
                    data["risk_level"],
                    data["status"],
                    data["expires_at"],
                    json.dumps(data["metadata"]),
                    data["created_at"],
                ),
            )
        audit_logger.log_confirmation_request(confirmation=confirmation)
        return confirmation

    def set_status(self, confirmation_id: str, status: ConfirmationStatus) -> bool:
        with db_connection() as db:
            result = db.execute(
                "UPDATE confirmations SET status = ? WHERE id = ?",
                (status.value, confirmation_id),
            )
        return result.rowcount > 0

    def list_pending(self) -> list[dict]:
        with db_connection() as db:
            rows = db.execute(
                "SELECT * FROM confirmations WHERE status = ? ORDER BY created_at DESC",
                (ConfirmationStatus.PENDING.value,),
            ).fetchall()
        return [
            {
                "id": row["id"],
                "prompt": row["prompt"],
                "risk_level": row["risk_level"],
                "status": row["status"],
                "metadata": json.loads(row["metadata_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]


confirmation_store = ConfirmationStore()
