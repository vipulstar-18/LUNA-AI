import pytest

from app.core.enums import RiskLevel
from app.tools.base import BaseTool
from app.tools.exceptions import ToolValidationError
from app.tools.registry import ToolRegistry


class AddTool(BaseTool):
    name = "test.add"
    description = "Add two integers."
    input_schema = {
        "type": "object",
        "properties": {
            "left": {"type": "integer"},
            "right": {"type": "integer"},
        },
        "required": ["left", "right"],
    }
    output_schema = {
        "type": "object",
        "properties": {"total": {"type": "integer"}},
        "required": ["total"],
    }
    risk_level = RiskLevel.SAFE
    required_permissions = ["math.add"]
    requires_confirmation = False

    async def execute(self, arguments: dict) -> dict:
        return {"total": arguments["left"] + arguments["right"]}


class ReplacementAddTool(AddTool):
    description = "Replacement add tool."

    async def execute(self, arguments: dict) -> dict:
        return {"total": 42}


def test_register_tool_prevents_duplicates_unless_overwrite():
    registry = ToolRegistry()
    registry.register_tool(AddTool())

    with pytest.raises(ToolValidationError):
        registry.register_tool(AddTool())

    registry.register_tool(ReplacementAddTool(), overwrite=True)

    assert registry.get_tool("test.add").description == "Replacement add tool."


def test_unregister_tool_removes_registered_tool():
    registry = ToolRegistry()
    registry.register_tool(AddTool())

    assert registry.unregister_tool("test.add") is True
    assert registry.get_tool("test.add") is None
    assert registry.unregister_tool("test.add") is False


def test_list_tools_returns_registered_tool_definitions():
    registry = ToolRegistry()
    registry.register_tool(AddTool())

    tools = registry.list_tools()

    assert len(tools) == 1
    assert tools[0].name == "test.add"
    assert tools[0].input_schema["required"] == ["left", "right"]
    assert tools[0].output_schema["required"] == ["total"]
    assert tools[0].required_permissions == ["math.add"]


@pytest.mark.anyio
async def test_execute_tool_returns_structured_success():
    registry = ToolRegistry()
    registry.register_tool(AddTool())

    result = await registry.execute_tool("test.add", {"left": 2, "right": 3})

    assert result.success is True
    assert result.tool_name == "test.add"
    assert result.output == {"total": 5}
    assert result.error is None


@pytest.mark.anyio
async def test_execute_missing_tool_returns_structured_error():
    registry = ToolRegistry()

    result = await registry.execute_tool("test.missing", {"left": 2})

    assert result.success is False
    assert result.tool_name == "test.missing"
    assert "Tool not found" in result.error
    assert result.metadata["error_type"] == "ToolNotFound"


@pytest.mark.anyio
async def test_execute_tool_validates_args_before_execution():
    registry = ToolRegistry()
    registry.register_tool(AddTool())

    result = await registry.execute_tool("test.add", {"left": 2})

    assert result.success is False
    assert "Missing required input field" in result.error
    assert result.metadata["error_type"] == "ToolValidationError"
