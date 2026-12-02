"""Appointment service - timezone-aware with overlap prevention."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Appointment, AppointmentStatus, Customer
from app.schemas.appointment import AppointmentCreate, AppointmentUpdate
from app.services import audit

_ACTIVE = (AppointmentStatus.scheduled.value, AppointmentStatus.rescheduled.value)


def _get(db: Session, workspace_id: str, appt_id: str) -> Appointment:
    appt = db.scalar(
        select(Appointment).where(
            Appointment.id == appt_id, Appointment.workspace_id == workspace_id
        )
    )
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    return appt


def _customer_in_workspace(db: Session, workspace_id: str, customer_id: str) -> Customer:
    customer = db.scalar(
        select(Customer).where(
            Customer.id == customer_id, Customer.workspace_id == workspace_id
        )
    )
    if not customer:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Customer not in workspace")
    return customer


def _normalize(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _find_conflicts(
    db: Session,
    workspace_id: str,
    starts_at: datetime,
    ends_at: datetime,
    assigned_user_id: Optional[str],
    exclude_id: Optional[str] = None,
) -> List[Appointment]:
    s, e = _normalize(starts_at), _normalize(ends_at)
    stmt = select(Appointment).where(
        Appointment.workspace_id == workspace_id,
        Appointment.status.in_(_ACTIVE),
        Appointment.starts_at < e,
        Appointment.ends_at > s,
    )
    if assigned_user_id:
        stmt = stmt.where(Appointment.assigned_user_id == assigned_user_id)
    if exclude_id:
        stmt = stmt.where(Appointment.id != exclude_id)
    return list(db.scalars(stmt))


def check_availability(
    db: Session,
    workspace_id: str,
    starts_at: datetime,
    ends_at: datetime,
    assigned_user_id: Optional[str] = None,
    exclude_id: Optional[str] = None,
) -> Tuple[bool, int]:
    conflicts = _find_conflicts(db, workspace_id, starts_at, ends_at, assigned_user_id, exclude_id)
    return len(conflicts) == 0, len(conflicts)


def list_appointments(
    db: Session,
    workspace_id: str,
    *,
    limit: int = 50,
    offset: int = 0,
) -> Tuple[list[Appointment], int]:
    base = select(Appointment).where(Appointment.workspace_id == workspace_id)
    count_stmt = select(func.count()).select_from(Appointment).where(
        Appointment.workspace_id == workspace_id
    )
    total = db.scalar(count_stmt) or 0
    base = base.order_by(Appointment.starts_at.asc()).limit(limit).offset(offset)
    return list(db.scalars(base)), total


def get_appointment(db: Session, workspace_id: str, appt_id: str) -> Appointment:
    return _get(db, workspace_id, appt_id)


def create_appointment(
    db: Session, workspace_id: str, actor_id: str, data: AppointmentCreate
) -> Appointment:
    _customer_in_workspace(db, workspace_id, data.customer_id)
    available, conflicts = check_availability(
        db, workspace_id, data.starts_at, data.ends_at, data.assigned_user_id
    )
    if not available:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Overlapping appointment ({conflicts} conflict(s))",
        )
    appt = Appointment(workspace_id=workspace_id, **data.model_dump())
    db.add(appt)
    db.flush()
    audit.record_event(
        db,
        workspace_id=workspace_id,
        actor_user_id=actor_id,
        event_type="appointment.created",
        target_type="appointment",
        target_id=appt.id,
        metadata={"starts_at": appt.starts_at.isoformat()},
    )
    db.commit()
    db.refresh(appt)
    return appt


def update_appointment(
    db: Session, workspace_id: str, actor_id: str, appt_id: str, data: AppointmentUpdate
) -> Appointment:
    appt = _get(db, workspace_id, appt_id)
    changes = data.model_dump(exclude_unset=True)

    if "customer_id" in changes and changes["customer_id"]:
        _customer_in_workspace(db, workspace_id, changes["customer_id"])

    new_start = changes.get("starts_at", appt.starts_at)
    new_end = changes.get("ends_at", appt.ends_at)
    new_assigned = changes.get("assigned_user_id", appt.assigned_user_id)
    new_status = changes.get("status", appt.status)

    if new_status is not None and new_status not in {s.value for s in AppointmentStatus}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")

    # Only re-check overlap when the time/resource actually changes and it stays active.
    time_changed = "starts_at" in changes or "ends_at" in changes
    if new_status in _ACTIVE and (time_changed or "assigned_user_id" in changes):
        available, conflicts = check_availability(
            db, workspace_id, new_start, new_end, new_assigned, exclude_id=appt.id
        )
        if not available:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Overlapping appointment ({conflicts} conflict(s))",
            )

    for field, value in changes.items():
        setattr(appt, field, value)
    audit.record_event(
        db,
        workspace_id=workspace_id,
        actor_user_id=actor_id,
        event_type="appointment.updated",
        target_type="appointment",
        target_id=appt.id,
        metadata={"fields": list(changes.keys())},
    )
    db.commit()
    db.refresh(appt)
    return appt