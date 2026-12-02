"""Registered assistant tools.

Each tool has a strict Pydantic argument schema, a risk level, a minimum role
and a handler that calls the *same* application services used by the REST API.
Handlers never touch the database directly for business logic and never trust
arguments for identity - workspace + actor come from the authenticated context.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Customer, EmailEvent, Role, Task, TaskStatus
from app.services import appointment as appt_service
from app.services import customer as customer_service
from app.services import task as task_service


@dataclass
class ToolResult:
    outcome: str  # success | needs_info | error
    data: Any = None
    reply: Optional[str] = None
    approval_required: bool = False


# --------------------------------------------------------------------------- #
# Argument schemas
# --------------------------------------------------------------------------- #
class SearchCustomersArgs(BaseModel):
    query: Optional[str] = Field(default=None, max_length=200)


class GetActivityArgs(BaseModel):
    name: Optional[str] = Field(default=None, max_length=200)
    customer_id: Optional[str] = None


class CreateCustomerArgs(BaseModel):
    name: Optional[str] = Field(default=None, max_length=200)
    email: Optional[str] = None
    phone: Optional[str] = None


class CreateTaskArgs(BaseModel):
    title: Optional[str] = Field(default=None, max_length=300)
    description: Optional[str] = None
    priority: str = "medium"


class CheckAvailabilityArgs(BaseModel):
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    assigned_user_id: Optional[str] = None


class CreateAppointmentArgs(BaseModel):
    customer_name: Optional[str] = Field(default=None, max_length=200)
    customer_id: Optional[str] = None
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    service: Optional[str] = None


class PrepareEmailArgs(BaseModel):
    customer_name: Optional[str] = Field(default=None, max_length=200)
    purpose: Optional[str] = Field(default=None, max_length=500)


class SendEmailArgs(BaseModel):
    customer_id: Optional[str] = None
    subject: Optional[str] = Field(default=None, max_length=300)
    body: Optional[str] = None


class EmptyArgs(BaseModel):
    """Concrete empty argument model (BaseModel cannot be instantiated directly)."""


# --------------------------------------------------------------------------- #
# Handlers
# --------------------------------------------------------------------------- #
def _resolve_customer_by_name(db: Session, workspace_id: str, name: str) -> Optional[Customer]:
    return db.scalar(
        select(Customer)
        .where(
            Customer.workspace_id == workspace_id,
            Customer.name.ilike(f"%{name}%"),
            Customer.archived_at.is_(None),
        )
        .order_by(Customer.created_at.desc())
    )


def _search_customers(db, ws, actor, args: SearchCustomersArgs) -> ToolResult:
    items, total = customer_service.list_customers(db, ws, q=args.query, limit=20)
    if not items:
        return ToolResult("success", data={"count": 0}, reply="No matching customers found.")
    names = ", ".join(c.name for c in items[:10])
    return ToolResult(
        "success",
        data={"count": total, "customers": [c.name for c in items]},
        reply=f"Found {total} customer(s): {names}.",
    )


def _get_activity(db, ws, actor, args: GetActivityArgs) -> ToolResult:
    customer = None
    if args.customer_id:
        customer = customer_service._get(db, ws, args.customer_id)
    elif args.name:
        customer = _resolve_customer_by_name(db, ws, args.name)
    if not customer:
        return ToolResult(
            "needs_info", reply="Which customer's activity should I look up? Please share a name."
        )
    events = customer_service.customer_activity(db, ws, customer.id, limit=20)
    return ToolResult(
        "success",
        data={"customer": customer.name, "events": len(events)},
        reply=f"{customer.name} has {len(events)} recorded activity event(s).",
    )


def _create_customer(db, ws, actor, args: CreateCustomerArgs) -> ToolResult:
    if not args.name:
        return ToolResult("needs_info", reply="What is the customer's name?")
    from app.schemas.customer import CustomerCreate

    customer = customer_service.create_customer(
        db, ws, actor.id, CustomerCreate(name=args.name, email=args.email, phone=args.phone)
    )
    return ToolResult("success", data={"id": customer.id}, reply=f"Created customer {customer.name}.")


def _create_task(db, ws, actor, args: CreateTaskArgs) -> ToolResult:
    if not args.title:
        return ToolResult("needs_info", reply="What should the task be titled?")
    from app.schemas.task import TaskCreate

    task = task_service.create_task(
        db, ws, actor.id, TaskCreate(title=args.title, description=args.description, priority=args.priority)
    )
    return ToolResult("success", data={"id": task.id}, reply=f"Created task '{task.title}'.")


def _check_availability(db, ws, actor, args: CheckAvailabilityArgs) -> ToolResult:
    if not args.starts_at or not args.ends_at:
        return ToolResult(
            "needs_info",
            reply="Please provide the start and end time you'd like to check (ISO 8601).",
        )
    available, conflicts = appt_service.check_availability(
        db, ws, args.starts_at, args.ends_at, args.assigned_user_id
    )
    if available:
        return ToolResult("success", data={"available": True}, reply="That slot is available.")
    return ToolResult(
        "success", data={"available": False, "conflicts": conflicts},
        reply=f"That slot has {conflicts} conflicting appointment(s).",
    )


def _create_appointment(db, ws, actor, args: CreateAppointmentArgs) -> ToolResult:
    if not args.customer_id and not args.customer_name:
        return ToolResult("needs_info", reply="Which customer is this appointment for?")
    if not args.starts_at or not args.ends_at:
        return ToolResult("needs_info", reply="Please provide the appointment start and end time.")
    customer = None
    if args.customer_id:
        customer = customer_service._get(db, ws, args.customer_id)
    else:
        customer = _resolve_customer_by_name(db, ws, args.customer_name)
    if not customer:
        return ToolResult("error", reply="I couldn't find that customer in this workspace.")
    from app.schemas.appointment import AppointmentCreate

    # Sensitive: do not execute here; the orchestrator creates an approval.
    payload = AppointmentCreate(
        customer_id=customer.id,
        starts_at=args.starts_at,
        ends_at=args.ends_at,
        service=args.service,
    )
    return ToolResult(
        "success",
        data=payload.model_dump(mode="json"),
        reply=(
            f"I've prepared a booking for {customer.name} at "
            f"{args.starts_at.isoformat()}. It needs your approval before it's confirmed."
        ),
        approval_required=True,
    )


def _prepare_email(db, ws, actor, args: PrepareEmailArgs) -> ToolResult:
    if not args.customer_name:
        return ToolResult("needs_info", reply="Who should this email be addressed to?")
    customer = _resolve_customer_by_name(db, ws, args.customer_name)
    if not customer:
        return ToolResult("error", reply="I couldn't find that customer in this workspace.")
    purpose = args.purpose or "a friendly follow-up"
    subject = f"Following up - {customer.name}"
    body = f"Hi {customer.name},\n\nI wanted to reach out regarding {purpose}.\n\nBest regards"
    ev = EmailEvent(
        workspace_id=ws,
        related_customer_id=customer.id,
        status="draft",
        provider_id="mock",
    )
    db.add(ev)
    db.commit()
    return ToolResult(
        "success",
        data={"to": customer.email, "subject": subject, "body": body, "email_event_id": ev.id},
        reply=f"Drafted an email to {customer.name}:\n\nSubject: {subject}\n\n{body}",
    )


def _send_email(db, ws, actor, args: SendEmailArgs) -> ToolResult:
    # Direct calls are refused; sending must go through the approval flow.
    return ToolResult(
        "error",
        reply="Sending email requires an approved request. Please prepare the email first, then approve it.",
    )


def _execute_create_appointment(db, ws, actor, args: CreateAppointmentArgs) -> ToolResult:
    """Perform the real booking (called only after approval)."""
    from app.schemas.appointment import AppointmentCreate

    customer = None
    if args.customer_id:
        customer = customer_service._get(db, ws, args.customer_id)
    elif args.customer_name:
        customer = _resolve_customer_by_name(db, ws, args.customer_name)
    if not customer:
        return ToolResult("error", reply="Customer not found in this workspace.")
    if not args.starts_at or not args.ends_at:
        return ToolResult("error", reply="Missing appointment time.")
    appt = appt_service.create_appointment(
        db, ws, actor.id,
        AppointmentCreate(
            customer_id=customer.id,
            starts_at=args.starts_at,
            ends_at=args.ends_at,
            service=args.service,
        ),
    )
    return ToolResult(
        "success", data={"appointment_id": appt.id},
        reply=f"Booked {customer.name} at {args.starts_at.isoformat()}.",
    )


def _execute_send_email(db, ws, actor, args: SendEmailArgs) -> ToolResult:
    """Perform the real (mock) send after approval."""
    customer = None
    if args.customer_id:
        customer = customer_service._get(db, ws, args.customer_id)
    if not customer:
        return ToolResult("error", reply="Recipient not found in this workspace.")
    ev = EmailEvent(
        workspace_id=ws,
        related_customer_id=customer.id,
        status="sent",
        provider_id="mock",
        sent_at=datetime.now(timezone.utc),
    )
    db.add(ev)
    db.commit()
    return ToolResult(
        "success", data={"email_event_id": ev.id},
        reply=f"Sent email to {customer.name} (mock provider).",
    )


def _generate_summary(db, ws, actor, args) -> ToolResult:
    from app.models import Appointment
    from datetime import timedelta

    now = datetime.now(timezone.utc)
    total_cust = len(list(db.scalars(select(Customer).where(
        Customer.workspace_id == ws, Customer.archived_at.is_(None)))))
    open_tasks = len(list(db.scalars(select(Task).where(
        Task.workspace_id == ws, Task.status != TaskStatus.completed.value))))
    upcoming = len(list(db.scalars(select(Appointment).where(
        Appointment.workspace_id == ws,
        Appointment.starts_at >= now,
        Appointment.starts_at <= now + timedelta(days=7),
    ))))
    return ToolResult(
        "success",
        data={"customers": total_cust, "open_tasks": open_tasks, "upcoming_7d": upcoming},
        reply=(
            f"Workspace snapshot: {total_cust} active customer(s), {open_tasks} open task(s), "
            f"and {upcoming} appointment(s) in the next 7 days."
        ),
    )


def _list_overdue_tasks(db, ws, actor, args) -> ToolResult:
    now = datetime.now(timezone.utc)
    tasks = list(db.scalars(
        select(Task)
        .where(
            Task.workspace_id == ws,
            Task.due_at.isnot(None),
            Task.due_at < now,
            Task.status != TaskStatus.completed.value,
        )
        .order_by(Task.due_at.asc())
        .limit(20)
    ))
    if not tasks:
        return ToolResult("success", data={"count": 0}, reply="No overdue tasks. Nice work!")
    names = ", ".join(t.title for t in tasks[:10])
    return ToolResult(
        "success",
        data={"count": len(tasks), "tasks": [t.title for t in tasks]},
        reply=f"{len(tasks)} overdue task(s): {names}.",
    )


# --------------------------------------------------------------------------- #
# Registry
# --------------------------------------------------------------------------- #
@dataclass
class ToolSpec:
    name: str
    description: str
    args_model: type[BaseModel]
    risk: str  # read | write | sensitive
    min_role: str
    handler: Callable[..., ToolResult]
    approval_payload_model: Optional[type[BaseModel]] = None
    executor: Optional[Callable[..., ToolResult]] = None


REGISTRY: dict[str, ToolSpec] = {
    "search_customers": ToolSpec(
        "search_customers", "Search permitted customer records", SearchCustomersArgs,
        "read", Role.staff.value, _search_customers,
    ),
    "get_customer_activity": ToolSpec(
        "get_customer_activity", "Retrieve a customer's activity", GetActivityArgs,
        "read", Role.staff.value, _get_activity,
    ),
    "create_customer": ToolSpec(
        "create_customer", "Create a customer record", CreateCustomerArgs,
        "write", Role.staff.value, _create_customer,
    ),
    "create_task": ToolSpec(
        "create_task", "Create a task", CreateTaskArgs,
        "write", Role.staff.value, _create_task,
    ),
    "check_availability": ToolSpec(
        "check_availability", "Find open appointment slots", CheckAvailabilityArgs,
        "read", Role.staff.value, _check_availability,
    ),
    "create_appointment": ToolSpec(
        "create_appointment", "Book an appointment (requires approval)", CreateAppointmentArgs,
        "sensitive", Role.staff.value, _create_appointment,
        approval_payload_model=CreateAppointmentArgs, executor=_execute_create_appointment,
    ),
    "prepare_email": ToolSpec(
        "prepare_email", "Draft a customer email (no sending)", PrepareEmailArgs,
        "write", Role.staff.value, _prepare_email,
    ),
    "send_approved_email": ToolSpec(
        "send_approved_email", "Send an approved message", SendEmailArgs,
        "sensitive", Role.manager.value, _send_email,
        approval_payload_model=SendEmailArgs, executor=_execute_send_email,
    ),
    "generate_summary": ToolSpec(
        "generate_summary", "Summarize permitted business activity", EmptyArgs,
        "read", Role.staff.value, _generate_summary,
    ),
    "list_overdue_tasks": ToolSpec(
        "list_overdue_tasks", "List overdue follow-up tasks", EmptyArgs,
        "read", Role.staff.value, _list_overdue_tasks,
    ),
}