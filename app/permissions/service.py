from app.core.enums import PermissionStatus, RiskLevel
from app.core.models import ConfirmationRequest, ToolDefinition
from app.safety.policies import safety_engine


class PermissionService:
    def evaluate_tool(self, tool: ToolDefinition, arguments: dict, actor_id: str | None = None) -> PermissionStatus:
        decision = safety_engine.evaluate_text(f"{tool.name} {arguments}")
        if decision.status == PermissionStatus.BLOCKED:
            return PermissionStatus.BLOCKED
        if tool.requires_confirmation or decision.requires_confirmation or tool.risk_level in {RiskLevel.HIGH, "HIGH"}:
            return PermissionStatus.REQUIRES_CONFIRMATION
        return PermissionStatus.ALLOWED

    def confirmation_for_tool(self, tool: ToolDefinition, arguments: dict) -> ConfirmationRequest:
        return ConfirmationRequest(
            prompt=f"Allow LUNA to run {tool.name} with arguments {arguments}?",
            risk_level=tool.risk_level,
            metadata={"tool_name": tool.name, "arguments": arguments},
        )


permission_service = PermissionService()
