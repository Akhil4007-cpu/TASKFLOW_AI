"""LLM provider adapter.

The application is provider-agnostic: the orchestrator asks a provider for a
*plan* (a JSON object) and never gives the model database credentials. A
deterministic ``MockProvider`` is the default so the product works with no API
key and so AI behaviour is testable without network calls.
"""
from __future__ import annotations

import re
from typing import Any, Optional, Protocol

from app.core.config import settings


class Plan(dict):
    """A provider plan: {reply, tool, arguments}."""


class Provider(Protocol):
    def complete(self, system: str, user: str) -> Plan: ...


class MockProvider:
    """Deterministic, offline provider using keyword heuristics.

    It maps common natural-language requests to registered tools. This keeps the
    MVP fully functional and the tests deterministic.
    """

    name = "mock"

    def complete(self, system: str, user: str) -> Plan:
        text = user.lower()

        # --- read-only lookups ---
        if "overdue" in text and ("task" in text or "follow" in text):
            return Plan(reply="", tool="list_overdue_tasks", arguments={})
        if "summary" in text or "summar" in text or "overview" in text:
            return Plan(reply="", tool="generate_summary", arguments={})
        if "activity" in text or "history" in text:
            name = self._extract_after(text, ["activity for", "history for", "activity of", "history of"])
            return Plan(reply="", tool="get_customer_activity", arguments={"name": name} if name else {})
        if "available" in text or "availability" in text or "free slot" in text or "open slot" in text:
            return Plan(reply="", tool="check_availability", arguments={})
        if "find" in text or "search" in text or "look up" in text or "who is" in text:
            name = self._extract_after(text, ["find ", "search for ", "search ", "look up ", "who is "])
            return Plan(reply="", tool="search_customers", arguments={"query": name} if name else {})

        # --- write actions ---
        if "book" in text or "appointment" in text or "schedule" in text:
            dts = re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?Z?", text, flags=re.IGNORECASE)
            args: dict[str, Any] = {}
            name = self._extract_after(text, ["for "])
            if name:
                name = re.split(r"\s+at\s+|\d{4}-\d{2}", name)[0].strip()
                if name:
                    args["customer_name"] = name
            if len(dts) >= 2:
                args["starts_at"] = dts[0]
                args["ends_at"] = dts[1]
            return Plan(reply="", tool="create_appointment", arguments=args)
        if "email" in text or "mail" in text:
            if "send" in text:
                return Plan(reply="", tool="send_approved_email", arguments={})
            return Plan(reply="", tool="prepare_email", arguments={})
        if "task" in text and ("create" in text or "add" in text or "new" in text):
            return Plan(reply="", tool="create_task", arguments={})
        if "customer" in text and ("create" in text or "add" in text or "new" in text):
            return Plan(reply="", tool="create_customer", arguments={})

        # --- fallback: plain answer ---
        return Plan(
            reply=(
                "I can help you search customers, review tasks and appointments, "
                "check availability, prepare an email, or draft a follow-up. "
                "Try: \"find customers named Acme\", \"show overdue tasks\", or "
                "\"check availability tomorrow\"."
            ),
            tool=None,
            arguments={},
        )

    @staticmethod
    def _extract_after(text: str, prefixes: list[str]) -> Optional[str]:
        for p in prefixes:
            idx = text.find(p)
            if idx != -1:
                rest = text[idx + len(p):].strip()
                # stop at punctuation / filler
                rest = re.split(r"[.,!?]| please| for me| today| tomorrow", rest)[0].strip()
                rest = MockProvider._strip_fillers(rest)
                return rest or None
        return None

    @staticmethod
    def _strip_fillers(value: str) -> str:
        fillers = [
            "customers named ", "customer named ", "customers called ",
            "customer called ", "named ", "called ", "the ", "a ", "an ",
        ]
        changed = True
        while changed:
            changed = False
            low = value.lower()
            for f in fillers:
                if low.startswith(f):
                    value = value[len(f):].strip()
                    changed = True
                    break
        return value


def get_provider() -> Provider:
    """Return the configured provider. Falls back to MockProvider."""
    provider = (settings.ai_provider or "mock").lower()
    if provider == "mock":
        return MockProvider()
    # Real providers are optional and intentionally not required for the MVP.
    # They can be added behind this same interface without touching the app.
    return MockProvider()