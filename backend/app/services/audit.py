"""Audit / activity event recording."""
from __future__ import annotations

import json
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models import ActivityEvent


def record_event(
    db: Session,
    *,
    workspace_id: str,
    actor_user_id: Optional[str],
    event_type: str,
    target_type: Optional[str] = None,
    target_id: Optional[str] = None,
    outcome: str = "success",
    correlation_id: Optional[str] = None,
    metadata: Optional[dict[str, Any]] = None,
) -> ActivityEvent:
    event = ActivityEvent(
        workspace_id=workspace_id,
        actor_user_id=actor_user_id,
        event_type=event_type,
        target_type=target_type,
        target_id=target_id,
        outcome=outcome,
        correlation_id=correlation_id,
        metadata_json=json.dumps(metadata) if metadata else None,
    )
    db.add(event)
    return event