import pytest

from app.core.enums import RiskLevel
from app.tools.base import BaseTool
from app.tools.exceptions import ToolValidationError
from app.tools.registry import ToolRegistry, register_tool


class EchoTool(BaseTool):
    name = "test.echo"
    description = "Echo a required message."
    input_schema = {
        "type": "object",
        "properties": {"message": {"type": "string"}, "count": {"type": "integer"}},
        "required": ["message"],
    }
    output_schema = {
        "type": "object",
        "properties": {"message": {"type": "string"}},
        "required": ["message"],
    }
    risk_level = RiskLevel.SAFE
    required_permissions = ["tool.echo"]
    requires_confirmation = False

    async def execute(self, arguments: dict) -> dict:
        return {"message": arguments["message"], "count": arguments.get("count", 1)}


class BrokenTool(EchoTool):
    name = "test.broken"

    async def execute(self, arguments: dict) -> dict:
        raise RuntimeError("boom")


@pytest.mark.anyio
async def test_base_tool_returns_structured_success_result():
    result = await EchoTool().run({"message": "hello", "count": 2})

    assert result.success is True
    assert result.tool_name == "test.echo"
    assert result.output == {"message": "hello", "count": 2}
    assert result.error is None
    assert result.completed_at >= result.started_at


@pytest.mark.anyio
async def test_base_tool_validates_required_input_fields():
    result = await EchoTool().run({})

    assert result.success is False
    assert "Missing required input field" in result.error
    assert result.metadata["error_type"] == "ToolValidationError"


@pytest.mark.anyio
async def test_base_tool_validates_json_schema_types():
    result = await EchoTool().run({"message": "hello", "count": "two"})

    assert result.success is False
    assert "count" in result.error
    assert "integer" in result.error


@pytest.mark.anyio
async def test_tool_errors_do_not_crash_the_app():
    result = await BrokenTool().run({"message": "hello"})

    assert result.success is False
    assert result.error == "boom"
    assert result.metadata["error_type"] == "RuntimeError"


def test_tool_definition_contains_required_metadata():
    definition = EchoTool().definition()

    assert definition.name == "test.echo"
    assert definition.description == "Echo a required message."
    assert definition.input_schema["required"] == ["message"]
    assert definition.output_schema["required"] == ["message"]
    assert definition.risk_level == RiskLevel.SAFE
    assert definition.required_permissions == ["tool.echo"]
    assert definition.requires_confirmation is False


def test_registry_accepts_base_tool_and_legacy_handler():
    registry = ToolRegistry()
    registry.register_tool(EchoTool())

    assert registry.get("test.echo").required_permissions == ["tool.echo"]
    assert registry.handler_for("test.echo")({"message": "hi"}) == {"message": "hi", "count": 1}

    @register_tool(
        "test.decorated",
        "Decorated legacy function.",
        input_schema={"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
        output_schema={"type": "object"},
        required_permissions=["tool.decorated"],
    )
    def decorated(arguments: dict) -> dict:
        return {"hello": arguments["name"]}

    assert decorated({"name": "LUNA"}) == {"hello": "LUNA"}


def test_registry_handler_raises_validation_error_for_failed_result():
    registry = ToolRegistry()
    registry.register_tool(EchoTool())

    with pytest.raises(ToolValidationError):
        registry.handler_for("test.echo")({})
