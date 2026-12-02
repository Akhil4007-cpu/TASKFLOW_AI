"""Assistant, approvals, activity and dashboard routes."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.graph import run_assistant
from app.core.deps import get_current_user, get_workspace_member, require_role
from app.db.session import get_db
from app.models import (
    ActivityEvent,
    Appointment,
    AppointmentStatus,
    Customer,
    Role,
    Task,
    TaskStatus,
    WorkspaceMember,
)
from app.schemas.assistant import (
    ActivityOut,
    ApprovalDecisionRequest,
    ApprovalOut,
    AssistantRequest,
    AssistantResponse,
    DashboardOut,
)
from app.schemas.auth import MembershipOut, UserOut
from app.services import approval as approval_service

router = APIRouter(tags=["assistant"])


@router.get("/me", response_model=UserOut)
def me(user=Depends(get_current_user), db: Session = Depends(get_db)):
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


@router.post("/assistant/runs", response_model=AssistantResponse)
def assistant_runs(
    data: AssistantRequest,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    return run_assistant(db, member, member.user, data.message, data.correlation_id)


@router.get("/approvals", response_model=list[ApprovalOut])
def list_approvals(
    status: Optional[str] = None,
    member: WorkspaceMember = Depends(require_role(Role.manager)),
    db: Session = Depends(get_db),
):
    rows = approval_service.list_approvals(db, member.workspace_id, status_filter=status)
    return [ApprovalOut.model_validate(r) for r in rows]


@router.post("/approvals/{approval_id}/decision", response_model=ApprovalOut)
def decide_approval(
    approval_id: str,
    data: ApprovalDecisionRequest,
    member: WorkspaceMember = Depends(require_role(Role.manager)),
    db: Session = Depends(get_db),
):
    approval, _ = approval_service.decide(
        db,
        workspace_id=member.workspace_id,
        actor=member,
        approval_id=approval_id,
        decision=data.decision,
        idempotency_key=data.idempotency_key,
    )
    return ApprovalOut.model_validate(approval)


@router.get("/activity", response_model=list[ActivityOut])
def list_activity(
    limit: int = Query(100, ge=1, le=500),
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(ActivityEvent)
        .where(ActivityEvent.workspace_id == member.workspace_id)
        .order_by(ActivityEvent.created_at.desc())
        .limit(limit)
    )
    return [ActivityOut.model_validate(r) for r in rows]


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    from datetime import datetime, timezone

    ws = member.workspace_id
    now = datetime.now(timezone.utc)
    active_customers = db.scalar(
        select(func.count()).select_from(Customer).where(
            Customer.workspace_id == ws, Customer.archived_at.is_(None)
        )
    ) or 0
    open_tasks = db.scalar(
        select(func.count()).select_from(Task).where(
            Task.workspace_id == ws, Task.status != TaskStatus.completed.value
        )
    ) or 0
    overdue_tasks = db.scalar(
        select(func.count()).select_from(Task).where(
            Task.workspace_id == ws,
            Task.status != TaskStatus.completed.value,
            Task.due_at.isnot(None),
            Task.due_at < now,
        )
    ) or 0
    upcoming = db.scalar(
        select(func.count()).select_from(Appointment).where(
            Appointment.workspace_id == ws,
            Appointment.status.in_(
                [AppointmentStatus.scheduled.value, AppointmentStatus.rescheduled.value]
            ),
            Appointment.starts_at >= now,
        )
    ) or 0
    return DashboardOut(
        active_customers=active_customers,
        open_tasks=open_tasks,
        overdue_tasks=overdue_tasks,
        upcoming_appointments=upcoming,
    )