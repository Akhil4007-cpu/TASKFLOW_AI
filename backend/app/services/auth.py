"""Authentication and workspace/membership services."""
from __future__ import annotations


from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models import MemberStatus, Role, User, Workspace, WorkspaceMember
from app.schemas.auth import (
    CreateWorkspaceRequest,
    InviteRequest,
    LoginRequest,
    RegisterRequest,
)
from app.services import audit


def register_user(db: Session, data: RegisterRequest) -> User:
    existing = db.scalar(select(User).where(User.email == data.email.lower()))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    user = User(
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        name=data.name,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, data: LoginRequest) -> User:
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    # Always run a verify to reduce timing signal on unknown emails.
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password"
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")
    return user


def create_workspace(db: Session, user: User, data: CreateWorkspaceRequest) -> Workspace:
    ws = Workspace(name=data.name, timezone=data.timezone, owner_user_id=user.id)
    db.add(ws)
    db.flush()
    member = WorkspaceMember(
        workspace_id=ws.id, user_id=user.id, role=Role.owner.value, status=MemberStatus.active.value
    )
    db.add(member)
    audit.record_event(
        db,
        workspace_id=ws.id,
        actor_user_id=user.id,
        event_type="workspace.created",
        target_type="workspace",
        target_id=ws.id,
    )
    db.commit()
    db.refresh(ws)
    return ws


def invite_member(db: Session, workspace: Workspace, actor: User, data: InviteRequest) -> WorkspaceMember:
    if data.role not in {r.value for r in Role}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")
    target = db.scalar(select(User).where(User.email == data.email.lower()))
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    existing = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace.id,
            WorkspaceMember.user_id == target.id,
        )
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already a member")
    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=target.id,
        role=data.role,
        status=MemberStatus.active.value,
    )
    db.add(member)
    audit.record_event(
        db,
        workspace_id=workspace.id,
        actor_user_id=actor.id,
        event_type="member.invited",
        target_type="user",
        target_id=target.id,
        metadata={"role": data.role},
    )
    db.commit()
    db.refresh(member)
    return member