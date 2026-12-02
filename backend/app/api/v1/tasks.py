"""Task routes (workspace-scoped)."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_workspace_member
from app.db.session import get_db
from app.models import WorkspaceMember
from app.schemas.common import Page
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate
from app.services import task as service

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=Page[TaskOut])
def list_tasks(
    status: Optional[str] = None,
    assignee_user_id: Optional[str] = None,
    overdue: bool = False,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    items, total = service.list_tasks(
        db, member.workspace_id, status_filter=status,
        assignee_user_id=assignee_user_id, overdue=overdue, limit=limit, offset=offset,
    )
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.post("", response_model=TaskOut, status_code=201)
def create_task(
    data: TaskCreate,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    return service.create_task(db, member.workspace_id, member.user_id, data)


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: str,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    return service.get_task(db, member.workspace_id, task_id)


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: str,
    data: TaskUpdate,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    return service.update_task(db, member.workspace_id, member.user_id, task_id, data)