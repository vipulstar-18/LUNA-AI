from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import RiskLevel
from app.core.time_utils import utc_now


class AuditEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    event_type: str = Field(min_length=1)
    actor_id: str | None = None
    command_id: UUID | str | None = None
    risk_level: RiskLevel | str = RiskLevel.SAFE
    payload: dict[str, Any] = Field(default_factory=dict)


class AuditEventRead(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    id: UUID = Field(default_factory=uuid4)
    event_type: str
    actor_id: str | None = None
    command_id: UUID | str | None = None
    risk_level: RiskLevel | str = RiskLevel.SAFE
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)
