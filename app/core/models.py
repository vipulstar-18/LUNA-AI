from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.enums import (
    ConfirmationStatus,
    DeviceTrustLevel,
    MemoryType,
    PermissionStatus,
    RiskLevel,
)
from app.core.time_utils import utc_now


JsonDict = dict[str, Any]


class LunaBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)


class UserCommand(LunaBaseModel):
    id: UUID = Field(default_factory=uuid4)
    text: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    session_id: str | None = None
    source: str = Field(default="api", min_length=1)
    metadata: JsonDict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)

    @field_validator("text", "user_id", "source")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be blank")
        return stripped


class AssistantResponse(LunaBaseModel):
    id: UUID = Field(default_factory=uuid4)
    command_id: UUID | None = None
    message: str = Field(min_length=1)
    risk_level: RiskLevel = RiskLevel.SAFE
    metadata: JsonDict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class PlanStep(LunaBaseModel):
    id: UUID = Field(default_factory=uuid4)
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    tool_name: str | None = None
    risk_level: RiskLevel = RiskLevel.LOW
    requires_confirmation: bool = False
    order: int = Field(ge=0)
    metadata: JsonDict = Field(default_factory=dict)


class Plan(LunaBaseModel):
    id: UUID = Field(default_factory=uuid4)
    command_id: UUID | None = None
    goal: str = Field(min_length=1)
    steps: list[PlanStep] = Field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.LOW
    metadata: JsonDict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class ToolDefinition(LunaBaseModel):
    name: str = Field(min_length=1, pattern=r"^[a-zA-Z][a-zA-Z0-9_.-]*$")
    description: str = Field(min_length=1)
    input_schema: JsonDict = Field(default_factory=dict)
    output_schema: JsonDict = Field(default_factory=dict)
    risk_level: RiskLevel = RiskLevel.LOW
    required_permissions: list[str] = Field(default_factory=list)
    requires_confirmation: bool = False
    enabled: bool = True
    metadata: JsonDict = Field(default_factory=dict)


class ToolExecutionRequest(LunaBaseModel):
    id: UUID = Field(default_factory=uuid4)
    tool_name: str = Field(min_length=1)
    arguments: JsonDict = Field(default_factory=dict)
    command_id: UUID | None = None
    plan_step_id: UUID | None = None
    permission_status: PermissionStatus = PermissionStatus.REQUIRES_CONFIRMATION
    created_at: datetime = Field(default_factory=utc_now)


class ToolExecutionResult(LunaBaseModel):
    id: UUID = Field(default_factory=uuid4)
    request_id: UUID
    success: bool
    output: Any = None
    error: str | None = None
    started_at: datetime = Field(default_factory=utc_now)
    completed_at: datetime | None = None
    metadata: JsonDict = Field(default_factory=dict)


class ConfirmationRequest(LunaBaseModel):
    id: UUID = Field(default_factory=uuid4)
    prompt: str = Field(min_length=1)
    command_id: UUID | None = None
    plan_step_id: UUID | None = None
    risk_level: RiskLevel = RiskLevel.MEDIUM
    status: ConfirmationStatus = ConfirmationStatus.PENDING
    expires_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)
    metadata: JsonDict = Field(default_factory=dict)


class AuditEvent(LunaBaseModel):
    id: UUID = Field(default_factory=uuid4)
    event_type: str = Field(min_length=1)
    actor_id: str | None = None
    command_id: UUID | None = None
    risk_level: RiskLevel = RiskLevel.SAFE
    payload: JsonDict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class MemoryItem(LunaBaseModel):
    id: UUID = Field(default_factory=uuid4)
    memory_type: MemoryType
    content: str = Field(min_length=1)
    user_id: str | None = None
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    metadata: JsonDict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class DeviceProfile(LunaBaseModel):
    id: UUID = Field(default_factory=uuid4)
    device_id: str = Field(min_length=1)
    display_name: str = Field(min_length=1)
    trust_level: DeviceTrustLevel = DeviceTrustLevel.UNKNOWN
    owner_user_id: str | None = None
    capabilities: list[str] = Field(default_factory=list)
    metadata: JsonDict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)
    last_seen_at: datetime | None = None
