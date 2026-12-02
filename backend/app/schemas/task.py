"""Task schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: Optional[str] = None
    assignee_user_id: Optional[str] = None
    customer_id: Optional[str] = None
    due_at: Optional[datetime] = None
    priority: str = Field(default="medium")


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=300)
    description: Optional[str] = None
    assignee_user_id: Optional[str] = None
    customer_id: Optional[str] = None
    due_at: Optional[datetime] = None
    priority: Optional[str] = None
    status: Optional[str] = None


class TaskOut(ORMModel):
    id: str
    workspace_id: str
    title: str
    description: Optional[str]
    assignee_user_id: Optional[str]
    customer_id: Optional[str]
    due_at: Optional[datetime]
    priority: str
    status: str
    created_at: datetime
    updated_at: datetime