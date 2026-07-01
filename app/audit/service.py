from typing import Any

from app.audit.audit_logger import audit_logger
from app.audit.schemas import AuditEventRead


class AuditService:
    """Compatibility facade for older code paths.

    New code should import app.audit.audit_logger.audit_logger directly.
    """

    def record(
        self,
        event_type: str,
        *,
        actor_id: str | None = None,
        command_id: Any = None,
        risk_level: str = "SAFE",
        payload: dict[str, Any] | None = None,
    ) -> AuditEventRead:
        return audit_logger.log_event(
            event_type=event_type,
            actor_id=actor_id,
            command_id=command_id,
            risk_level=risk_level,
            payload=payload or {},
        )

    def list_events(self, limit: int = 100) -> list[dict[str, Any]]:
        return [event.model_dump(mode="json") for event in audit_logger.list_events(limit=limit)]

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        event = audit_logger.get_event(event_id)
        return event.model_dump(mode="json") if event else None


audit_service = AuditService()
