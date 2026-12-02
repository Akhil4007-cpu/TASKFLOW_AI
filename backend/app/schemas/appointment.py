"""Appointment schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import ORMModel


class AppointmentCreate(BaseModel):
    customer_id: str
    assigned_user_id: Optional[str] = None
    starts_at: datetime
    ends_at: datetime
    timezone: str = Field(default="UTC", max_length=64)
    service: Optional[str] = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _check_range(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        return self


class AppointmentUpdate(BaseModel):
    customer_id: Optional[str] = None
    assigned_user_id: Optional[str] = None
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    timezone: Optional[str] = Field(default=None, max_length=64)
    service: Optional[str] = Field(default=None, max_length=200)
    status: Optional[str] = None


class AvailabilityRequest(BaseModel):
    starts_at: datetime
    ends_at: datetime
    assigned_user_id: Optional[str] = None

    @model_validator(mode="after")
    def _check_range(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        return self


class AvailabilityOut(BaseModel):
    available: bool
    conflicts: int


class AppointmentOut(ORMModel):
    id: str
    workspace_id: str
    customer_id: str
    assigned_user_id: Optional[str]
    starts_at: datetime
    ends_at: datetime
    timezone: str
    service: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime