"""Mock account actions the agent can propose.

These stand in for real backend calls (Stripe, auth service, billing DB). They're
deterministic and side-effect-free so the agent's tool-calling and the approval gate
are exercised for real without touching anything live.

``RISKY_TOOLS`` are actions that always require human approval before executing, even
when the agent is confident — this is the "propose → gate → execute" boundary.
"""

from __future__ import annotations

import hashlib
from typing import Callable

RISKY_TOOLS = {"issue_refund"}

# A short, human-readable description of each tool for the LLM prompt.
TOOL_SPECS = {
    "lookup_subscription": "Look up a customer's current plan and next renewal date. args: {email}",
    "issue_refund": "Issue a refund to a customer's original payment method. args: {email, reason}",
    "send_password_reset": "Send a password-reset email to a customer. args: {email}",
}


def _fake_plan(email: str) -> str:
    plans = ["Free", "Pro", "Business"]
    return plans[int(hashlib.sha256(email.encode()).hexdigest(), 16) % len(plans)]


def lookup_subscription(email: str) -> dict:
    plan = _fake_plan(email)
    return {
        "email": email,
        "plan": plan,
        "seats": 1 if plan == "Free" else 5,
        "next_renewal": "2026-09-01",
        "status": "active",
    }


def issue_refund(email: str, reason: str = "") -> dict:
    ref = "re_" + hashlib.sha256((email + reason).encode()).hexdigest()[:12]
    return {"email": email, "refund_id": ref, "status": "refunded", "reason": reason}


def send_password_reset(email: str) -> dict:
    return {"email": email, "status": "reset_email_sent"}


REGISTRY: dict[str, Callable[..., dict]] = {
    "lookup_subscription": lookup_subscription,
    "issue_refund": issue_refund,
    "send_password_reset": send_password_reset,
}


def execute_tool(name: str, args: dict) -> dict:
    if name not in REGISTRY:
        raise ValueError(f"Unknown tool: {name}")
    return REGISTRY[name](**args)
