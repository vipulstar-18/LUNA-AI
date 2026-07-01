from __future__ import annotations

from datetime import datetime
import re
from typing import Any
from uuid import UUID, uuid4

from app.audit.schemas import AuditEventCreate, AuditEventRead
from app.core.enums import RiskLevel
from app.core.time_utils import utc_now
from app.storage.database import get_connection, json_dumps, json_loads


SECRET_KEYWORDS = (
    "api_key",
    "apikey",
    "authorization",
    "auth_token",
    "bearer",
    "client_secret",
    "cookie",
    "credential",
    "password",
    "private_key",
    "refresh_token",
    "secret",
    "session",
    "token",
)

REDACTED = "[REDACTED]"
SECRET_VALUE_PATTERNS = (
    re.compile(r"(?i)(password|passwd|api[_-]?key|token|secret|authorization)\s*[:=]\s*([^,\s;]+)"),
    re.compile(r"(?i)bearer\s+[a-z0-9._~+/=-]+"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9_]{8,}\b"),
    re.compile(r"\bxoxb-[A-Za-z0-9-]{8,}\b"),
)


def sanitize_for_audit(value: Any) -> Any:
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for key, item in value.items():
            key_text = str(key)
            if _looks_secret_key(key_text):
                sanitized[key_text] = REDACTED
            else:
                sanitized[key_text] = sanitize_for_audit(item)
        return sanitized
    if isinstance(value, list):
        return [sanitize_for_audit(item) for item in value]
    if isinstance(value, tuple):
        return [sanitize_for_audit(item) for item in value]
    if isinstance(value, str):
        return _redact_secret_fragments(value)
    return value


def _looks_secret_key(key: str) -> bool:
    normalized = key.lower().replace("-", "_")
    return any(keyword in normalized for keyword in SECRET_KEYWORDS)


def _looks_like_secret_value(value: str) -> bool:
    lowered = value.lower()
    if lowered.startswith(("bearer ", "sk-", "xoxb-", "ghp_")):
        return True
    return False


def _redact_secret_fragments(value: str) -> str:
    if _looks_like_secret_value(value):
        return REDACTED
    redacted = value
    for pattern in SECRET_VALUE_PATTERNS:
        redacted = pattern.sub(lambda match: f"{match.group(1)}={REDACTED}" if match.lastindex and match.lastindex >= 2 else REDACTED, redacted)
    return redacted


class AuditLogger:
    def log_event(
        self,
        event_type: str,
        *,
        actor_id: str | None = None,
        command_id: UUID | str | None = None,
        risk_level: RiskLevel | str = RiskLevel.SAFE,
        payload: dict[str, Any] | None = None,
    ) -> AuditEventRead:
        event = AuditEventRead(
            id=uuid4(),
            event_type=event_type,
            actor_id=actor_id,
            command_id=command_id,
            risk_level=risk_level,
            payload=sanitize_for_audit(payload or {}),
            created_at=utc_now(),
        )
        self._insert(event)
        return event

    def log_incoming_command(self, *, command_id: UUID | str, actor_id: str, text: str, source: str) -> AuditEventRead:
        return self.log_event(
            "command.received",
            actor_id=actor_id,
            command_id=command_id,
            risk_level=RiskLevel.LOW,
            payload={"text": text, "source": source},
        )

    def log_generated_plan(self, *, command_id: UUID | str | None, actor_id: str | None, plan: Any) -> AuditEventRead:
        plan_payload = plan.model_dump(mode="json") if hasattr(plan, "model_dump") else plan
        return self.log_event(
            "plan.generated",
            actor_id=actor_id,
            command_id=command_id,
            risk_level=plan_payload.get("risk_level", RiskLevel.LOW) if isinstance(plan_payload, dict) else RiskLevel.LOW,
            payload={"plan": plan_payload},
        )

    def log_permission_decision(
        self,
        *,
        actor_id: str | None,
        command_id: UUID | str | None = None,
        subject: str,
        decision: Any,
        reason: str | None = None,
    ) -> AuditEventRead:
        status = getattr(decision, "status", decision)
        risk_level = getattr(decision, "risk_level", RiskLevel.LOW)
        return self.log_event(
            "permission.decision",
            actor_id=actor_id,
            command_id=command_id,
            risk_level=risk_level,
            payload={"subject": subject, "status": str(status), "reason": reason or getattr(decision, "reason", None)},
        )

    def log_confirmation_request(self, *, confirmation: Any, actor_id: str | None = None) -> AuditEventRead:
        payload = confirmation.model_dump(mode="json") if hasattr(confirmation, "model_dump") else confirmation
        return self.log_event(
            "confirmation.requested",
            actor_id=actor_id,
            command_id=payload.get("command_id") if isinstance(payload, dict) else None,
            risk_level=payload.get("risk_level", RiskLevel.MEDIUM) if isinstance(payload, dict) else RiskLevel.MEDIUM,
            payload={"confirmation": payload},
        )

    def log_confirmation_status(
        self,
        *,
        confirmation_id: str,
        status: str,
        actor_id: str | None = None,
    ) -> AuditEventRead:
        normalized = status.lower()
        event_type = "confirmation.approved" if normalized == "approved" else "confirmation.denied" if normalized == "denied" else "confirmation.updated"
        return self.log_event(
            event_type,
            actor_id=actor_id,
            risk_level=RiskLevel.MEDIUM,
            payload={"confirmation_id": confirmation_id, "status": status},
        )

    def log_tool_execution(
        self,
        *,
        tool_name: str,
        actor_id: str | None,
        command_id: UUID | str | None = None,
        arguments: dict[str, Any] | None = None,
        success: bool | None = None,
        result_id: UUID | str | None = None,
        error: str | None = None,
        risk_level: RiskLevel | str = RiskLevel.LOW,
    ) -> AuditEventRead:
        return self.log_event(
            "tool.execution",
            actor_id=actor_id,
            command_id=command_id,
            risk_level=risk_level,
            payload={
                "tool_name": tool_name,
                "arguments": arguments or {},
                "success": success,
                "result_id": str(result_id) if result_id else None,
                "error": error,
            },
        )

    def log_error(
        self,
        *,
        error: Exception | str,
        actor_id: str | None = None,
        command_id: UUID | str | None = None,
        context: dict[str, Any] | None = None,
    ) -> AuditEventRead:
        return self.log_event(
            "error",
            actor_id=actor_id,
            command_id=command_id,
            risk_level=RiskLevel.HIGH,
            payload={"error": str(error), "context": context or {}},
        )

    def list_events(self, *, limit: int = 100, offset: int = 0) -> list[AuditEventRead]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT * FROM audit_events
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
        return [self._row_to_event(row) for row in rows]

    def get_event(self, event_id: UUID | str) -> AuditEventRead | None:
        with get_connection() as connection:
            row = connection.execute(
                "SELECT * FROM audit_events WHERE id = ?",
                (str(event_id),),
            ).fetchone()
        return self._row_to_event(row) if row else None

    def _insert(self, event: AuditEventRead) -> None:
        data = event.model_dump(mode="json")
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO audit_events
                (id, event_type, actor_id, command_id, risk_level, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["id"],
                    data["event_type"],
                    data["actor_id"],
                    data["command_id"],
                    data["risk_level"],
                    json_dumps(data["payload"]),
                    data["created_at"],
                ),
            )

    def _row_to_event(self, row: Any) -> AuditEventRead:
        return AuditEventRead(
            id=row["id"],
            event_type=row["event_type"],
            actor_id=row["actor_id"],
            command_id=row["command_id"],
            risk_level=row["risk_level"],
            payload=json_loads(row["payload_json"], default={}) or {},
            created_at=datetime.fromisoformat(row["created_at"].replace("Z", "+00:00")),
        )


audit_logger = AuditLogger()
