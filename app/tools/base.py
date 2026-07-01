from abc import ABC, abstractmethod
from collections.abc import Callable
import inspect
from typing import Any

from app.core.enums import RiskLevel
from app.core.models import ToolDefinition
from app.core.time_utils import utc_now
from app.tools.exceptions import ToolValidationError
from app.tools.schemas import ToolExecutionResult


ToolHandler = Callable[[dict[str, Any]], Any]


class BaseTool(ABC):
    name: str = ""
    description: str = ""
    input_schema: dict[str, Any] = {"type": "object", "properties": {}, "required": []}
    output_schema: dict[str, Any] = {"type": "object"}
    risk_level: RiskLevel = RiskLevel.LOW
    required_permissions: list[str] = []
    requires_confirmation: bool = False
    enabled: bool = True
    metadata: dict[str, Any] = {}

    def __init__(self) -> None:
        missing = [
            field_name
            for field_name in ("name", "description", "input_schema", "output_schema", "risk_level", "required_permissions", "requires_confirmation")
            if not hasattr(self, field_name)
        ]
        if missing:
            raise ToolValidationError(f"Tool is missing required fields: {', '.join(missing)}")
        if not self.name.strip():
            raise ToolValidationError("Tool name must not be blank")
        if not self.description.strip():
            raise ToolValidationError("Tool description must not be blank")

    @abstractmethod
    async def execute(self, arguments: dict[str, Any]) -> Any:
        """Run the tool and return its raw output."""

    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name=self.name,
            description=self.description,
            input_schema=self.input_schema,
            output_schema=self.output_schema,
            risk_level=self.risk_level,
            required_permissions=list(self.required_permissions),
            requires_confirmation=self.requires_confirmation,
            enabled=self.enabled,
            metadata=dict(self.metadata),
        )

    def validate_input(self, arguments: dict[str, Any]) -> None:
        if not isinstance(arguments, dict):
            raise ToolValidationError("Tool arguments must be an object")
        required = self.input_schema.get("required", [])
        missing = [field for field in required if field not in arguments]
        if missing:
            raise ToolValidationError(f"Missing required input field(s): {', '.join(missing)}")
        properties = self.input_schema.get("properties", {})
        for field_name, schema in properties.items():
            if field_name in arguments and "type" in schema and not _matches_json_type(arguments[field_name], schema["type"]):
                raise ToolValidationError(f"Input field '{field_name}' must be {schema['type']}")

    async def run(self, arguments: dict[str, Any]) -> ToolExecutionResult:
        started_at = utc_now()
        try:
            self.validate_input(arguments)
            output = await self.execute(arguments)
            return ToolExecutionResult(
                tool_name=self.name,
                success=True,
                output=output,
                started_at=started_at,
                completed_at=utc_now(),
            )
        except Exception as exc:
            return ToolExecutionResult(
                tool_name=self.name,
                success=False,
                error=str(exc),
                started_at=started_at,
                completed_at=utc_now(),
                metadata={"error_type": type(exc).__name__},
            )

    def run_sync(self, arguments: dict[str, Any]) -> ToolExecutionResult:
        import anyio

        return anyio.run(self.run, arguments)


class FunctionTool(BaseTool):
    def __init__(
        self,
        handler: ToolHandler,
        *,
        name: str,
        description: str,
        input_schema: dict[str, Any],
        output_schema: dict[str, Any],
        risk_level: RiskLevel,
        required_permissions: list[str],
        requires_confirmation: bool,
    ) -> None:
        self._handler = handler
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.output_schema = output_schema
        self.risk_level = risk_level
        self.required_permissions = required_permissions
        self.requires_confirmation = requires_confirmation
        super().__init__()

    async def execute(self, arguments: dict[str, Any]) -> Any:
        result = self._handler(arguments)
        if inspect.isawaitable(result):
            return await result
        return result


def _matches_json_type(value: Any, expected_type: str | list[str]) -> bool:
    if isinstance(expected_type, list):
        return any(_matches_json_type(value, item) for item in expected_type)
    type_map = {
        "array": list,
        "boolean": bool,
        "integer": int,
        "number": (int, float),
        "object": dict,
        "string": str,
    }
    if expected_type == "null":
        return value is None
    python_type = type_map.get(expected_type)
    if python_type is None:
        return True
    if expected_type == "integer" and isinstance(value, bool):
        return False
    if expected_type == "number" and isinstance(value, bool):
        return False
    return isinstance(value, python_type)
