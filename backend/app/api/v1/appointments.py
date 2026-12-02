"""Appointment routes (workspace-scoped)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_workspace_member
from app.db.session import get_db
from app.models import WorkspaceMember
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentUpdate,
    AvailabilityOut,
    AvailabilityRequest,
)
from app.schemas.common import Page
from app.services import appointment as service

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.get("", response_model=Page[AppointmentOut])
def list_appointments(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    items, total = service.list_appointments(db, member.workspace_id, limit=limit, offset=offset)
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.post("/check-availability", response_model=AvailabilityOut)
def check_availability(
    data: AvailabilityRequest,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    available, conflicts = service.check_availability(
        db, member.workspace_id, data.starts_at, data.ends_at, data.assigned_user_id
    )
    return AvailabilityOut(available=available, conflicts=conflicts)


@router.post("", response_model=AppointmentOut, status_code=201)
def create_appointment(
    data: AppointmentCreate,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    return service.create_appointment(db, member.workspace_id, member.user_id, data)


@router.get("/{appointment_id}", response_model=AppointmentOut)
def get_appointment(
    appointment_id: str,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    return service.get_appointment(db, member.workspace_id, appointment_id)


@router.patch("/{appointment_id}", response_model=AppointmentOut)
def update_appointment(
    appointment_id: str,
    data: AppointmentUpdate,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    return service.update_appointment(db, member.workspace_id, member.user_id, appointment_id, data)