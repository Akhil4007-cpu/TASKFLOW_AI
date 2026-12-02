"""Task service with validated status transitions and workspace scoping."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Priority, Task, TaskStatus, WorkspaceMember
from app.schemas.task import TaskCreate, TaskUpdate
from app.services import audit

# Allowed status transitions (state machine).
_TRANSITIONS: dict[str, set[str]] = {
    TaskStatus.open.value: {TaskStatus.in_progress.value, TaskStatus.blocked.value},
    TaskStatus.in_progress.value: {
        TaskStatus.blocked.value,
        TaskStatus.completed.value,
        TaskStatus.open.value,
    },
    TaskStatus.blocked.value: {TaskStatus.in_progress.value, TaskStatus.open.value},
    TaskStatus.completed.value: set(),
}


def _get(db: Session, workspace_id: str, task_id: str) -> Task:
    task = db.scalar(
        select(Task).where(Task.id == task_id, Task.workspace_id == workspace_id)
    )
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


def _validate_assignee(db: Session, workspace_id: str, user_id: Optional[str]) -> None:
    if not user_id:
        return
    member = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Assignee is not a workspace member"
        )


def _validate_priority(priority: str) -> None:
    if priority not in {p.value for p in Priority}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid priority")


def list_tasks(
    db: Session,
    workspace_id: str,
    *,
    status_filter: Optional[str] = None,
    assignee_user_id: Optional[str] = None,
    overdue: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> Tuple[list[Task], int]:
    stmt = select(Task).where(Task.workspace_id == workspace_id)
    count_stmt = select(func.count()).select_from(Task).where(Task.workspace_id == workspace_id)
    if status_filter:
        if status_filter not in {s.value for s in TaskStatus}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
        stmt = stmt.where(Task.status == status_filter)
        count_stmt = count_stmt.where(Task.status == status_filter)
    if assignee_user_id:
        stmt = stmt.where(Task.assignee_user_id == assignee_user_id)
        count_stmt = count_stmt.where(Task.assignee_user_id == assignee_user_id)
    if overdue:
        now = datetime.now(timezone.utc)
        stmt = stmt.where(Task.due_at.isnot(None), Task.due_at < now, Task.status != TaskStatus.completed.value)
        count_stmt = count_stmt.where(
            Task.due_at.isnot(None), Task.due_at < now, Task.status != TaskStatus.completed.value
        )
    total = db.scalar(count_stmt) or 0
    stmt = stmt.order_by(Task.created_at.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt)), total


def get_task(db: Session, workspace_id: str, task_id: str) -> Task:
    return _get(db, workspace_id, task_id)


def create_task(db: Session, workspace_id: str, actor_id: str, data: TaskCreate) -> Task:
    _validate_priority(data.priority)
    _validate_assignee(db, workspace_id, data.assignee_user_id)
    task = Task(workspace_id=workspace_id, **data.model_dump())
    db.add(task)
    db.flush()
    audit.record_event(
        db,
        workspace_id=workspace_id,
        actor_user_id=actor_id,
        event_type="task.created",
        target_type="task",
        target_id=task.id,
        metadata={"title": task.title, "priority": task.priority},
    )
    db.commit()
    db.refresh(task)
    return task


def update_task(
    db: Session, workspace_id: str, actor_id: str, task_id: str, data: TaskUpdate
) -> Task:
    task = _get(db, workspace_id, task_id)
    changes = data.model_dump(exclude_unset=True)

    if "priority" in changes and changes["priority"] is not None:
        _validate_priority(changes["priority"])
    if "assignee_user_id" in changes:
        _validate_assignee(db, workspace_id, changes["assignee_user_id"])

    if "status" in changes and changes["status"] is not None:
        new_status = changes["status"]
        if new_status not in {s.value for s in TaskStatus}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
        allowed = _TRANSITIONS.get(task.status, set())
        if new_status != task.status and new_status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Invalid transition {task.status} -> {new_status}",
            )

    for field, value in changes.items():
        setattr(task, field, value)
    audit.record_event(
        db,
        workspace_id=workspace_id,
        actor_user_id=actor_id,
        event_type="task.updated",
        target_type="task",
        target_id=task.id,
        metadata={"fields": list(changes.keys())},
    )
    db.commit()
    db.refresh(task)
    return task