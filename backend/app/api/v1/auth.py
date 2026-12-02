"""Authentication & workspace routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_workspace_member, require_role
from app.db.session import get_db
from app.models import Role, User, Workspace, WorkspaceMember
from app.schemas.auth import (
    CreateWorkspaceRequest,
    InviteRequest,
    LoginRequest,
    MemberOut,
    MembershipOut,
    RegisterRequest,
    TokenResponse,
    UserOut,
    WorkspaceOut,
)
from app.schemas.common import Message
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    return auth_service.register_user(db, data)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    from app.core.security import create_access_token

    user = auth_service.authenticate(db, data)
    token = create_access_token(user.id)
    from app.core.config import settings

    return TokenResponse(access_token=token, expires_in=settings.access_token_expire_minutes * 60)


@router.post("/logout", response_model=Message)
def logout(_: User = Depends(get_current_user)):
    # Stateless JWT: client discards the token. Endpoint exists for symmetry/audit.
    return Message(detail="Logged out")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    memberships = [
        MembershipOut(
            workspace_id=m.workspace_id,
            workspace_name=m.workspace.name,
            role=m.role,
            status=m.status,
        )
        for m in user.memberships
    ]
    return UserOut(
        id=user.id, email=user.email, name=user.name, is_active=user.is_active,
        memberships=memberships,
    )


workspaces_router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@workspaces_router.post("", response_model=WorkspaceOut, status_code=status.HTTP_201_CREATED)
def create_workspace(
    data: CreateWorkspaceRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return auth_service.create_workspace(db, user, data)


@workspaces_router.get("/{workspace_id}/members", response_model=list[MemberOut])
def list_members(
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(WorkspaceMember).where(WorkspaceMember.workspace_id == member.workspace_id)
    )
    out = []
    for m in rows:
        out.append(MemberOut(
            id=m.id, user_id=m.user_id, email=m.user.email, name=m.user.name,
            role=m.role, status=m.status,
        ))
    return out


@workspaces_router.post(
    "/{workspace_id}/invites", response_model=MemberOut, status_code=status.HTTP_201_CREATED
)
def invite(
    data: InviteRequest,
    member: WorkspaceMember = Depends(require_role(Role.owner)),
    db: Session = Depends(get_db),
):
    ws = db.get(Workspace, member.workspace_id)
    m = auth_service.invite_member(db, ws, member.user, data)
    return MemberOut(
        id=m.id, user_id=m.user_id, email=m.user.email, name=m.user.name,
        role=m.role, status=m.status,
    )