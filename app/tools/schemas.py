from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import RiskLevel
from app.core.time_utils import utc_now


JsonDict = dict[str, Any]


class ToolExecutionResult(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    id: UUID = Field(default_factory=uuid4)
    tool_name: str = Field(min_length=1)
    success: bool
    output: Any = None
    error: str | None = None
    started_at: datetime = Field(default_factory=utc_now)
    completed_at: datetime = Field(default_factory=utc_now)
    metadata: JsonDict = Field(default_factory=dict)


class ToolSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    name: str = Field(min_length=1, pattern=r"^[a-zA-Z][a-zA-Z0-9_.-]*$")
    description: str = Field(min_length=1)
    input_schema: JsonDict = Field(default_factory=dict)
    output_schema: JsonDict = Field(default_factory=dict)
    risk_level: RiskLevel = RiskLevel.LOW
    required_permissions: list[str] = Field(default_factory=list)
    requires_confirmation: bool = False
    enabled: bool = True
    metadata: JsonDict = Field(default_factory=dict)
