import json
from typing import Any

from app.audit.audit_logger import audit_logger
from app.core.database import db_connection
from app.core.enums import PermissionStatus
from app.core.errors import ConfirmationRequiredError, PermissionDeniedError, ValidationError
from app.core.models import ToolExecutionRequest, ToolExecutionResult
from app.core.time_utils import utc_now
from app.permissions.confirmations import confirmation_store
from app.permissions.service import permission_service
from app.tools.registry import tool_registry
import app.tools.builtin  # noqa: F401


class ToolExecutor:
    def execute(self, request: ToolExecutionRequest, *, actor_id: str | None = None, confirmed: bool = False) -> ToolExecutionResult:
        definition = tool_registry.get(request.tool_name)
        if definition is None:
            raise ValidationError("Unknown tool", details={"tool_name": request.tool_name})

        permission = permission_service.evaluate_tool(definition, request.arguments, actor_id)
        audit_logger.log_permission_decision(
            actor_id=actor_id,
            command_id=request.command_id,
            subject=f"tool:{request.tool_name}",
            decision=permission,
        )
        audit_logger.log_event(
            "tool.requested",
            actor_id=actor_id,
            command_id=request.command_id,
            risk_level=definition.risk_level,
            payload={"tool_name": request.tool_name, "arguments": request.arguments, "permission": permission},
        )
        if permission == PermissionStatus.BLOCKED:
            audit_logger.log_error(
                error="Tool execution blocked by safety policy",
                actor_id=actor_id,
                command_id=request.command_id,
                context={"tool_name": request.tool_name},
            )
            raise PermissionDeniedError("Tool execution blocked by safety policy", details={"tool_name": request.tool_name})
        if permission == PermissionStatus.REQUIRES_CONFIRMATION and not confirmed:
            confirmation = confirmation_store.create(permission_service.confirmation_for_tool(definition, request.arguments))
            raise ConfirmationRequiredError(details={"confirmation_id": str(confirmation.id), "tool_name": request.tool_name})

        started_at = utc_now()
        try:
            output = tool_registry.handler_for(request.tool_name)(request.arguments)
            result = ToolExecutionResult(
                request_id=request.id,
                success=True,
                output=output,
                started_at=started_at,
                completed_at=utc_now(),
            )
        except Exception as exc:
            audit_logger.log_error(
                error=exc,
                actor_id=actor_id,
                command_id=request.command_id,
                context={"tool_name": request.tool_name},
            )
            result = ToolExecutionResult(
                request_id=request.id,
                success=False,
                error=str(exc),
                started_at=started_at,
                completed_at=utc_now(),
            )
        self._persist(request, result, actor_id)
        audit_logger.log_tool_execution(
            tool_name=request.tool_name,
            actor_id=actor_id,
            command_id=request.command_id,
            risk_level=definition.risk_level,
            arguments=request.arguments,
            success=result.success,
            result_id=result.id,
            error=result.error,
        )
        audit_logger.log_event(
            "tool.completed",
            actor_id=actor_id,
            command_id=request.command_id,
            risk_level=definition.risk_level,
            payload={"tool_name": request.tool_name, "success": result.success},
        )
        return result

    def _persist(self, request: ToolExecutionRequest, result: ToolExecutionResult, actor_id: str | None) -> None:
        with db_connection() as db:
            db.execute(
                """
                INSERT INTO tool_executions
                (id, request_id, tool_name, arguments_json, success, output_json, error, actor_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(result.id),
                    str(request.id),
                    request.tool_name,
                    json.dumps(request.arguments),
                    int(result.success),
                    json.dumps(result.output, default=str),
                    result.error,
                    actor_id,
                    utc_now().isoformat(),
                ),
            )

    def history(self, limit: int = 50) -> list[dict[str, Any]]:
        with db_connection() as db:
            rows = db.execute(
                "SELECT * FROM tool_executions ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "id": row["id"],
                "request_id": row["request_id"],
                "tool_name": row["tool_name"],
                "arguments": json.loads(row["arguments_json"]),
                "success": bool(row["success"]),
                "output": json.loads(row["output_json"]) if row["output_json"] else None,
                "error": row["error"],
                "actor_id": row["actor_id"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]


tool_executor = ToolExecutor()
