"""Auth, user and workspace schemas."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMModel


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=200)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class MembershipOut(ORMModel):
    workspace_id: str
    workspace_name: str
    role: str
    status: str


class UserOut(ORMModel):
    id: str
    email: EmailStr
    name: str
    is_active: bool
    memberships: List[MembershipOut] = []


class CreateWorkspaceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    timezone: str = Field(default="UTC", max_length=64)


class WorkspaceOut(ORMModel):
    id: str
    name: str
    timezone: str
    owner_user_id: str
    created_at: datetime


class InviteRequest(BaseModel):
    email: EmailStr
    role: str = Field(default="staff")


class MemberOut(ORMModel):
    id: str
    user_id: str
    email: Optional[str] = None
    name: Optional[str] = None
    role: str
    status: str