"""Assistant, approval and activity schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class AssistantRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    workspace_id: str
    correlation_id: Optional[str] = None


class ToolCallOut(BaseModel):
    tool_name: str
    validated_arguments: Optional[dict[str, Any]] = None
    outcome: str
    duration_ms: Optional[float] = None


class ApprovalOut(ORMModel):
    id: str
    workspace_id: str
    requester_id: str
    action_type: str
    payload_json: str
    status: str
    expires_at: Optional[datetime]
    executed_at: Optional[datetime]
    created_at: datetime


class AssistantResponse(BaseModel):
    run_id: str
    status: str
    reply: str
    tool_calls: List[ToolCallOut] = []
    approval_id: Optional[str] = None
    needs_approval: bool = False


class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")
    idempotency_key: Optional[str] = Field(default=None, max_length=120)


class ActivityOut(ORMModel):
    id: str
    workspace_id: str
    actor_user_id: Optional[str]
    event_type: str
    target_type: Optional[str]
    target_id: Optional[str]
    outcome: str
    correlation_id: Optional[str]
    metadata_json: Optional[str]
    created_at: datetime


class DashboardOut(BaseModel):
    active_customers: int
    open_tasks: int
    overdue_tasks: int
    upcoming_appointments: int