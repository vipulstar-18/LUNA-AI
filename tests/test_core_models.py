from datetime import UTC
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.core.enums import (
    ConfirmationStatus,
    DeviceTrustLevel,
    MemoryType,
    PermissionStatus,
    RiskLevel,
)
from app.core.errors import PermissionDeniedError
from app.core.models import (
    AssistantResponse,
    AuditEvent,
    ConfirmationRequest,
    DeviceProfile,
    MemoryItem,
    Plan,
    PlanStep,
    ToolDefinition,
    ToolExecutionRequest,
    ToolExecutionResult,
    UserCommand,
)


def test_user_command_defaults_are_json_friendly():
    command = UserCommand(text=" turn on lights ", user_id="user-1")
    dumped = command.model_dump(mode="json")

    assert isinstance(command.id, UUID)
    assert command.text == "turn on lights"
    assert dumped["id"] == str(command.id)
    assert command.created_at.tzinfo == UTC
    assert dumped["created_at"].endswith("Z")


def test_user_command_rejects_blank_text():
    with pytest.raises(ValidationError):
        UserCommand(text="   ", user_id="user-1")


def test_plan_and_plan_step_validate_order():
    step = PlanStep(
        name="Check permission",
        description="Verify the action is allowed",
        order=0,
        risk_level=RiskLevel.LOW,
    )
    plan = Plan(goal="Control a device", steps=[step], risk_level=RiskLevel.MEDIUM)

    assert plan.steps[0].order == 0
    assert plan.model_dump(mode="json")["risk_level"] == "MEDIUM"

    with pytest.raises(ValidationError):
        PlanStep(name="Bad", description="Invalid order", order=-1)


def test_tool_models_validate_name_and_result_shape():
    definition = ToolDefinition(
        name="devices.light.toggle",
        description="Toggle a light",
        input_schema={"type": "object"},
    )
    request = ToolExecutionRequest(
        tool_name=definition.name,
        arguments={"device_id": "lamp-1"},
        permission_status=PermissionStatus.ALLOWED,
    )
    result = ToolExecutionResult(request_id=request.id, success=True, output={"state": "on"})

    assert result.request_id == request.id
    assert request.model_dump(mode="json")["permission_status"] == "ALLOWED"

    with pytest.raises(ValidationError):
        ToolDefinition(name="1bad", description="Invalid tool name")


def test_confirmation_request_defaults_to_pending():
    confirmation = ConfirmationRequest(prompt="Allow this action?", risk_level=RiskLevel.HIGH)

    assert confirmation.status == ConfirmationStatus.PENDING
    assert confirmation.model_dump(mode="json")["status"] == "PENDING"


def test_remaining_core_models_serialize_enums_and_uuids():
    response = AssistantResponse(message="Done", risk_level=RiskLevel.SAFE)
    audit = AuditEvent(event_type="tool.completed", risk_level=RiskLevel.LOW)
    memory = MemoryItem(memory_type=MemoryType.PREFERENCE, content="User prefers concise replies")
    device = DeviceProfile(
        device_id="macbook-1",
        display_name="Vipul's MacBook",
        trust_level=DeviceTrustLevel.TRUSTED,
        capabilities=["voice", "dashboard"],
    )

    assert response.model_dump(mode="json")["risk_level"] == "SAFE"
    assert audit.model_dump(mode="json")["id"] == str(audit.id)
    assert memory.model_dump(mode="json")["memory_type"] == "PREFERENCE"
    assert device.model_dump(mode="json")["trust_level"] == "TRUSTED"


def test_memory_importance_must_be_between_zero_and_one():
    with pytest.raises(ValidationError):
        MemoryItem(memory_type=MemoryType.FACT, content="Out of range", importance=1.5)


def test_domain_errors_are_json_friendly():
    error = PermissionDeniedError(details={"tool": "devices.shutdown"})

    assert error.to_dict() == {
        "code": "permission_denied",
        "message": "Permission denied",
        "details": {"tool": "devices.shutdown"},
    }
