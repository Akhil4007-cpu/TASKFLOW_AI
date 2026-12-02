"""Bounded assistant orchestration (LangGraph-style stateful flow).

Flow:
  authenticate (done in deps) -> resolve workspace -> provider proposes a tool
  -> validate args (Pydantic) -> permission check -> [sensitive: create approval
  and wait] -> execute application service -> persist result + audit -> reply.

The model never receives DB credentials and can only call registered tools.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.ai import policies
from app.ai.provider import get_provider
from app.ai.tools import REGISTRY, ToolResult
from app.core.deps import WorkspaceMember
from app.models import AgentRun, AgentRunStatus, AgentToolEvent, User
from app.schemas.assistant import AssistantResponse, ToolCallOut
from app.services import approval as approval_service
from app.services import audit


def _build_system_prompt() -> str:
    lines = ["You are TASKFLOW AI, a business operations assistant.",
             "You may only use these registered tools:"]
    for spec in REGISTRY.values():
        lines.append(f"- {spec.name}: {spec.description} (risk={spec.risk}, min_role={spec.min_role})")
    lines.append("Never invent data. Ask one clarifying question if details are missing.")
    return "\n".join(lines)


def _finish_run(db: Session, run: AgentRun, status: str, summary: str) -> None:
    run.status = status
    run.result_summary = summary
    run.finished_at = datetime.now(timezone.utc)
    db.commit()


def run_assistant(
    db: Session,
    member: WorkspaceMember,
    user: User,
    message: str,
    correlation_id: Optional[str] = None,
) -> AssistantResponse:
    ws_id = member.workspace_id
    started = datetime.now(timezone.utc)
    run = AgentRun(
        workspace_id=ws_id,
        user_id=user.id,
        status=AgentRunStatus.ok.value,
        input_summary=message[:500],
        started_at=started,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    provider = get_provider()
    plan = provider.complete(_build_system_prompt(), message)
    tool_name = plan.get("tool")
    tool_calls: list[ToolCallOut] = []

    # No tool -> plain answer (question / chit-chat).
    if not tool_name:
        reply = plan.get("reply") or "I'm not sure how to help with that yet."
        _finish_run(db, run, AgentRunStatus.ok.value, reply)
        audit.record_event(
            db, workspace_id=ws_id, actor_user_id=user.id,
            event_type="assistant.run", target_type="agent_run", target_id=run.id,
            correlation_id=correlation_id, metadata={"tool": None},
        )
        return AssistantResponse(run_id=run.id, status="ok", reply=reply, tool_calls=[])

    spec = REGISTRY.get(tool_name)
    if not spec:
        reply = f"I tried to use an unknown tool '{tool_name}'."
        _finish_run(db, run, AgentRunStatus.failed.value, reply)
        return AssistantResponse(run_id=run.id, status="failed", reply=reply)

    # Permission check (server-side).
    if not policies.role_allows(member.role, spec.min_role):
        reply = f"You don't have permission to use {spec.name} (requires {spec.min_role})."
        _record_tool_event(db, run.id, spec.name, None, "permission_denied", 0.0)
        _finish_run(db, run, AgentRunStatus.failed.value, reply)
        return AssistantResponse(run_id=run.id, status="failed", reply=reply)

    # Argument validation.
    raw_args = plan.get("arguments") or {}
    t0 = time.perf_counter()
    try:
        args = spec.args_model(**raw_args)
        validated = json.loads(args.model_dump_json())
    except Exception as exc:
        duration = (time.perf_counter() - t0) * 1000
        reply = f"I couldn't understand the details for {spec.name}: {exc}"
        _record_tool_event(db, run.id, spec.name, raw_args, "validation_error", duration)
        _finish_run(db, run, AgentRunStatus.ok.value, reply)
        return AssistantResponse(run_id=run.id, status="ok", reply=reply)

    # Execute (or prepare approval for sensitive tools).
    result: ToolResult = spec.handler(db, ws_id, member, args)
    duration = (time.perf_counter() - t0) * 1000
    _record_tool_event(db, run.id, spec.name, validated, result.outcome, duration)
    tool_calls.append(
        ToolCallOut(tool_name=spec.name, validated_arguments=validated,
                    outcome=result.outcome, duration_ms=duration)
    )

    needs_approval = result.approval_required or policies.requires_approval(spec.name, spec.risk)
    if needs_approval and result.outcome == "success":
        payload = result.data if isinstance(result.data, dict) else validated
        approval = approval_service.create_approval(
            db,
            workspace_id=ws_id,
            requester_id=user.id,
            action_type=spec.name,
            payload=payload,
            idempotency_key=correlation_id,
        )
        reply = result.reply or f"{spec.name} requires approval."
        _finish_run(db, run, AgentRunStatus.needs_approval.value, reply)
        audit.record_event(
            db, workspace_id=ws_id, actor_user_id=user.id,
            event_type="assistant.run", target_type="agent_run", target_id=run.id,
            correlation_id=correlation_id, metadata={"tool": spec.name, "approval": approval.id},
        )
        return AssistantResponse(
            run_id=run.id, status="needs_approval", reply=reply,
            tool_calls=tool_calls, approval_id=approval.id, needs_approval=True,
        )

    reply = result.reply or "Done."
    _finish_run(db, run, AgentRunStatus.ok.value, reply)
    audit.record_event(
        db, workspace_id=ws_id, actor_user_id=user.id,
        event_type="assistant.run", target_type="agent_run", target_id=run.id,
        correlation_id=correlation_id, metadata={"tool": spec.name},
    )
    return AssistantResponse(run_id=run.id, status="ok", reply=reply, tool_calls=tool_calls)


def _record_tool_event(db, run_id, tool_name, args, outcome, duration_ms):
    db.add(AgentToolEvent(
        agent_run_id=run_id,
        tool_name=tool_name,
        validated_arguments=json.dumps(args, default=str) if args is not None else None,
        outcome=outcome,
        duration_ms=duration_ms,
    ))
    db.commit()