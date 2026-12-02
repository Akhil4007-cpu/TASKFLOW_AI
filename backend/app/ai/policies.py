"""AI policy: role ordering and approval rules."""
from __future__ import annotations

from app.models import Role

ROLE_ORDER = {Role.staff.value: 1, Role.manager.value: 2, Role.owner.value: 3}

# Default approval lifetime (minutes).
APPROVAL_TTL_MINUTES = 30

# Tools that always require human approval before execution.
SENSITIVE_TOOLS = {"create_appointment", "send_approved_email"}

MAX_TOOL_ITERATIONS = 4


def role_allows(member_role: str, required_role: str) -> bool:
    return ROLE_ORDER.get(member_role, 0) >= ROLE_ORDER.get(required_role, 0)


def requires_approval(tool_name: str, risk: str) -> bool:
    return risk == "sensitive" or tool_name in SENSITIVE_TOOLS