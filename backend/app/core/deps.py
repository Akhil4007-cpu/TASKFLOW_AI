"""Shared FastAPI dependencies: authentication, workspace and role guards."""
from __future__ import annotations

from typing import Optional

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import MemberStatus, Role, User, WorkspaceMember


def _extract_token(authorization: Optional[str]) -> str:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return parts[1]


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    token = _extract_token(authorization)
    try:
        payload = decode_access_token(token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = payload.get("sub")
    user = db.get(User, user_id) if user_id else None
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Inactive or unknown user")
    return user


def resolve_workspace(
    user: User,
    db: Session,
    workspace_id: Optional[str] = None,
) -> WorkspaceMember:
    """Resolve the caller's membership in the target workspace or raise 403/404."""
    if not workspace_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="workspace_id is required")
    member = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
            WorkspaceMember.status == MemberStatus.active.value,
        )
    )
    if not member:
        # Do not reveal whether the workspace exists.
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No access to workspace")
    return member


async def get_workspace_member(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceMember:
    # Accept workspace_id from the path, query string, or JSON body so the same
    # guard works uniformly across all endpoint styles.
    workspace_id = (
        request.path_params.get("workspace_id")
        or request.query_params.get("workspace_id")
    )
    if not workspace_id and request.method in ("POST", "PATCH", "PUT"):
        try:
            body = await request.json()
            if isinstance(body, dict):
                workspace_id = body.get("workspace_id")
        except Exception:
            workspace_id = None
    if not workspace_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="workspace_id is required"
        )
    return resolve_workspace(user, db, workspace_id)


_ROLE_ORDER = {Role.staff.value: 1, Role.manager.value: 2, Role.owner.value: 3}


def require_role(minimum: Role):
    """Dependency factory enforcing a minimum role within the workspace."""

    def _checker(member: WorkspaceMember = Depends(get_workspace_member)) -> WorkspaceMember:
        if _ROLE_ORDER.get(member.role, 0) < _ROLE_ORDER[minimum.value]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {minimum.value} role or higher",
            )
        return member

    return _checker