"""Customer schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMModel


class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=64)
    notes: Optional[str] = None
    tags: Optional[str] = Field(default=None, max_length=500)
    source: Optional[str] = Field(default=None, max_length=120)


class CustomerUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=64)
    notes: Optional[str] = None
    tags: Optional[str] = Field(default=None, max_length=500)
    source: Optional[str] = Field(default=None, max_length=120)


class CustomerOut(ORMModel):
    id: str
    workspace_id: str
    name: str
    email: Optional[str]
    phone: Optional[str]
    notes: Optional[str]
    tags: Optional[str]
    source: Optional[str]
    archived_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class CustomerActivityItem(BaseModel):
    event_type: str
    target_type: Optional[str]
    target_id: Optional[str]
    outcome: str
    created_at: datetime
    metadata_json: Optional[str] = None