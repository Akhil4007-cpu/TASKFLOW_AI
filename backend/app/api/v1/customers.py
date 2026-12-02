"""Customer routes (workspace-scoped)."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_workspace_member
from app.db.session import get_db
from app.models import WorkspaceMember
from app.schemas.common import Page
from app.schemas.customer import (
    CustomerActivityItem,
    CustomerCreate,
    CustomerOut,
    CustomerUpdate,
)
from app.services import customer as service

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("", response_model=Page[CustomerOut])
def list_customers(
    q: Optional[str] = None,
    include_archived: bool = False,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    items, total = service.list_customers(
        db, member.workspace_id, q=q, include_archived=include_archived, limit=limit, offset=offset
    )
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(
    data: CustomerCreate,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    return service.create_customer(db, member.workspace_id, member.user_id, data)


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: str,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    return service.get_customer(db, member.workspace_id, customer_id)


@router.patch("/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: str,
    data: CustomerUpdate,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    return service.update_customer(db, member.workspace_id, member.user_id, customer_id, data)


@router.delete("/{customer_id}", response_model=CustomerOut)
def archive_customer(
    customer_id: str,
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):
    return service.archive_customer(db, member.workspace_id, member.user_id, customer_id)


@router.get("/{customer_id}/activity", response_model=list[CustomerActivityItem])
def customer_activity(
    customer_id: str,
    limit: int = Query(50, ge=1, le=200),
    member: WorkspaceMember = Depends(get_workspace_member),
    db: Session = Depends(get_db),
):

    events = service.customer_activity(db, member.workspace_id, customer_id, limit)
    return [
        CustomerActivityItem(
            event_type=e.event_type,
            target_type=e.target_type,
            target_id=e.target_id,
            outcome=e.outcome,
            created_at=e.created_at,
            metadata_json=e.metadata_json,
        )
        for e in events
    ]