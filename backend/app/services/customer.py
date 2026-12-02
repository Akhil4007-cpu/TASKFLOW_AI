"""Customer CRM service - always workspace-scoped."""
from __future__ import annotations

from typing import Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Customer
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.services import audit


def _get(db: Session, workspace_id: str, customer_id: str) -> Customer:
    customer = db.scalar(
        select(Customer).where(
            Customer.id == customer_id, Customer.workspace_id == workspace_id
        )
    )
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    return customer


def list_customers(
    db: Session,
    workspace_id: str,
    *,
    q: Optional[str] = None,
    include_archived: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> Tuple[list[Customer], int]:
    stmt = select(Customer).where(Customer.workspace_id == workspace_id)
    count_stmt = select(func.count()).select_from(Customer).where(
        Customer.workspace_id == workspace_id
    )
    if not include_archived:
        stmt = stmt.where(Customer.archived_at.is_(None))
        count_stmt = count_stmt.where(Customer.archived_at.is_(None))
    if q:
        like = f"%{q}%"
        cond = or_(
            Customer.name.ilike(like),
            Customer.email.ilike(like),
            Customer.phone.ilike(like),
        )
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)
    total = db.scalar(count_stmt) or 0
    stmt = stmt.order_by(Customer.created_at.desc()).limit(limit).offset(offset)
    items = list(db.scalars(stmt))
    return items, total


def get_customer(db: Session, workspace_id: str, customer_id: str) -> Customer:
    return _get(db, workspace_id, customer_id)


def create_customer(
    db: Session, workspace_id: str, actor_id: str, data: CustomerCreate
) -> Customer:
    customer = Customer(workspace_id=workspace_id, **data.model_dump())
    db.add(customer)
    db.flush()
    audit.record_event(
        db,
        workspace_id=workspace_id,
        actor_user_id=actor_id,
        event_type="customer.created",
        target_type="customer",
        target_id=customer.id,
        metadata={"name": customer.name},
    )
    db.commit()
    db.refresh(customer)
    return customer


def update_customer(
    db: Session, workspace_id: str, actor_id: str, customer_id: str, data: CustomerUpdate
) -> Customer:
    customer = _get(db, workspace_id, customer_id)
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(customer, field, value)
    audit.record_event(
        db,
        workspace_id=workspace_id,
        actor_user_id=actor_id,
        event_type="customer.updated",
        target_type="customer",
        target_id=customer.id,
        metadata={"fields": list(changes.keys())},
    )
    db.commit()
    db.refresh(customer)
    return customer


def archive_customer(
    db: Session, workspace_id: str, actor_id: str, customer_id: str
) -> Customer:
    from app.db.base import utcnow

    customer = _get(db, workspace_id, customer_id)
    customer.archived_at = utcnow()
    audit.record_event(
        db,
        workspace_id=workspace_id,
        actor_user_id=actor_id,
        event_type="customer.archived",
        target_type="customer",
        target_id=customer.id,
    )
    db.commit()
    db.refresh(customer)
    return customer


def customer_activity(db: Session, workspace_id: str, customer_id: str, limit: int = 50):
    from app.models import ActivityEvent

    _get(db, workspace_id, customer_id)  # access check
    stmt = (
        select(ActivityEvent)
        .where(
            ActivityEvent.workspace_id == workspace_id,
            ActivityEvent.target_type == "customer",
            ActivityEvent.target_id == customer_id,
        )
        .order_by(ActivityEvent.created_at.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt))