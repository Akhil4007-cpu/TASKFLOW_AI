"""Approval request service: create, list, decide (approve/reject) with
permission re-validation, expiry and idempotency."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import policies
from app.ai.tools import REGISTRY
from app.models import ApprovalRequest, ApprovalStatus, WorkspaceMember
from app.services import audit


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_expires(value: Optional[datetime]) -> datetime:
    if value and value.tzinfo:
        return value.astimezone(timezone.utc)
    if value:
        return value.replace(tzinfo=timezone.utc)
    return _now() + timedelta(minutes=policies.APPROVAL_TTL_MINUTES)


def create_approval(
    db: Session,
    *,
    workspace_id: str,
    requester_id: str,
    action_type: str,
    payload: dict,
    idempotency_key: Optional[str] = None,
) -> ApprovalRequest:
    approval = ApprovalRequest(
        workspace_id=workspace_id,
        requester_id=requester_id,
        action_type=action_type,
        payload_json=json.dumps(payload),
        status=ApprovalStatus.pending.value,
        idempotency_key=idempotency_key,
        expires_at=_now() + timedelta(minutes=policies.APPROVAL_TTL_MINUTES),
    )
    db.add(approval)
    db.flush()
    audit.record_event(
        db,
        workspace_id=workspace_id,
        actor_user_id=requester_id,
        event_type="approval.requested",
        target_type="approval",
        target_id=approval.id,
        metadata={"action_type": action_type},
    )
    db.commit()
    db.refresh(approval)
    return approval


def list_approvals(
    db: Session, workspace_id: str, *, status_filter: Optional[str] = None
) -> list[ApprovalRequest]:
    stmt = select(ApprovalRequest).where(ApprovalRequest.workspace_id == workspace_id)
    if status_filter:
        stmt = stmt.where(ApprovalRequest.status == status_filter)
    return list(db.scalars(stmt.order_by(ApprovalRequest.created_at.desc())))


def get_approval(db: Session, workspace_id: str, approval_id: str) -> ApprovalRequest:
    approval = db.scalar(
        select(ApprovalRequest).where(
            ApprovalRequest.id == approval_id,
            ApprovalRequest.workspace_id == workspace_id,
        )
    )
    if not approval:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval not found")
    return approval


def _expire_if_needed(db: Session, approval: ApprovalRequest) -> None:
    if approval.status == ApprovalStatus.pending.value and approval.expires_at:
        if _parse_expires(approval.expires_at) < _now():
            approval.status = ApprovalStatus.expired.value
            audit.record_event(
                db,
                workspace_id=approval.workspace_id,
                actor_user_id=None,
                event_type="approval.expired",
                target_type="approval",
                target_id=approval.id,
            )
            db.commit()


def decide(
    db: Session,
    *,
    workspace_id: str,
    actor: WorkspaceMember,
    approval_id: str,
    decision: str,
    idempotency_key: Optional[str] = None,
):
    """Approve or reject an approval request.

    Returns (approval, execution_result). execution_result is None on reject.
    """
    approval = get_approval(db, workspace_id, approval_id)
    _expire_if_needed(db, approval)

    if approval.status != ApprovalStatus.pending.value:
        # Idempotent replay: if already executed with same key, return prior state.
        if approval.status == ApprovalStatus.approved.value and approval.idempotency_key and idempotency_key == approval.idempotency_key:
            return approval, {"status": "already_executed", "executed_at": approval.executed_at}
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Approval is {approval.status}, not pending",
        )

    # Only manager/owner may decide.
    if not policies.role_allows(actor.role, "manager"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Manager role required to decide approvals"
        )

    if decision == "reject":
        approval.status = ApprovalStatus.rejected.value
        approval.decided_by = actor.user_id
        audit.record_event(
            db,
            workspace_id=workspace_id,
            actor_user_id=actor.user_id,
            event_type="approval.rejected",
            target_type="approval",
            target_id=approval.id,
        )
        db.commit()
        db.refresh(approval)
        return approval, None

    # --- approve: revalidate everything immediately before execution ---
    spec = REGISTRY.get(approval.action_type)
    if not spec:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown action type")
    if not policies.role_allows(actor.role, spec.min_role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Requires {spec.min_role} role to execute {spec.name}",
        )

    payload = json.loads(approval.payload_json)
    # Revalidate arguments against the schema.
    try:
        args = spec.args_model(**payload)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid stored arguments: {exc}"
        )

    result = (spec.executor or spec.handler)(db, workspace_id, actor, args)
    if result.outcome == "error":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=result.reply or "Execution failed")

    approval.status = ApprovalStatus.approved.value
    approval.decided_by = actor.user_id
    approval.executed_at = _now()
    audit.record_event(
        db,
        workspace_id=workspace_id,
        actor_user_id=actor.user_id,
        event_type="approval.approved",
        target_type="approval",
        target_id=approval.id,
        metadata={"action_type": approval.action_type, "executed": True},
    )
    db.commit()
    db.refresh(approval)
    return approval, result