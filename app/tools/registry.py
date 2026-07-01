from collections.abc import Callable
from typing import Any

from app.core.enums import RiskLevel
from app.core.models import ToolDefinition
from app.core.time_utils import utc_now
from app.tools.base import BaseTool, FunctionTool, ToolHandler
from app.tools.exceptions import ToolValidationError
from app.tools.schemas import ToolExecutionResult


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register_tool(self, tool: BaseTool, *, overwrite: bool = False) -> None:
        if tool.name in self._tools and not overwrite:
            raise ToolValidationError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def register(
        self,
        definition: ToolDefinition,
        handler: ToolHandler | None = None,
        tool: BaseTool | None = None,
        *,
        overwrite: bool = False,
    ) -> None:
        registered_tool = tool
        if registered_tool is None:
            if handler is None:
                raise ToolValidationError("Tool registration requires a handler or BaseTool instance")
            registered_tool = FunctionTool(
                handler,
                name=definition.name,
                description=definition.description,
                input_schema=definition.input_schema,
                output_schema=definition.output_schema,
                risk_level=definition.risk_level,
                required_permissions=definition.required_permissions,
                requires_confirmation=definition.requires_confirmation,
            )
        self.register_tool(registered_tool, overwrite=overwrite)

    def unregister_tool(self, name: str) -> bool:
        return self._tools.pop(name, None) is not None

    def get_tool(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def list_tools(self) -> list[ToolDefinition]:
        return sorted((tool.definition() for tool in self._tools.values()), key=lambda item: item.name)

    async def execute_tool(self, name: str, arguments: dict[str, Any]) -> ToolExecutionResult:
        tool = self.get_tool(name)
        if tool is None:
            now = utc_now()
            return ToolExecutionResult(
                tool_name=name,
                success=False,
                error=f"Tool not found: {name}",
                started_at=now,
                completed_at=now,
                metadata={"error_type": "ToolNotFound"},
            )
        return await tool.run(arguments)

    def execute_tool_sync(self, name: str, arguments: dict[str, Any]) -> ToolExecutionResult:
        import anyio

        return anyio.run(self.execute_tool, name, arguments)

    def get(self, name: str) -> ToolDefinition | None:
        tool = self.get_tool(name)
        return tool.definition() if tool else None

    def tool_for(self, name: str) -> BaseTool:
        tool = self.get_tool(name)
        if tool is None:
            raise KeyError(name)
        return tool

    def handler_for(self, name: str) -> ToolHandler:
        def handler(arguments: dict[str, Any]) -> Any:
            result = self.execute_tool_sync(name, arguments)
            if not result.success:
                raise ToolValidationError(result.error or "Tool execution failed")
            return result.output

        return handler

    def list(self) -> list[ToolDefinition]:
        return self.list_tools()


tool_registry = ToolRegistry()


def register_tool(
    name: str,
    description: str,
    *,
    risk_level: RiskLevel = RiskLevel.LOW,
    requires_confirmation: bool = False,
    input_schema: dict[str, Any] | None = None,
    output_schema: dict[str, Any] | None = None,
    required_permissions: list[str] | None = None,
    overwrite: bool = False,
) -> Callable[[ToolHandler], ToolHandler]:
    def decorator(handler: ToolHandler) -> ToolHandler:
        tool_registry.register(
            ToolDefinition(
                name=name,
                description=description,
                risk_level=risk_level,
                requires_confirmation=requires_confirmation,
                input_schema=input_schema or {"type": "object"},
                output_schema=output_schema or {"type": "object"},
                required_permissions=required_permissions or [],
            ),
            handler,
            overwrite=overwrite,
        )
        return handler

    return decorator
