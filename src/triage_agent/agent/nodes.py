"""LangGraph node functions and the routing logic (the confidence/risk gate)."""

from __future__ import annotations

import json

from langgraph.types import interrupt

from triage_agent.agent.llm import reason
from triage_agent.agent.state import Decision, TriageState
from triage_agent.config import settings
from triage_agent.knowledge.retriever import RetrievedChunk, retrieve
from triage_agent.tools.actions import RISKY_TOOLS, execute_tool


def retrieve_node(state: TriageState) -> dict:
    query = f"{state['subject']}\n{state['body']}"
    chunks = retrieve(query)
    return {"retrieved": [c.__dict__ for c in chunks]}


def reason_node(state: TriageState) -> dict:
    chunks = [RetrievedChunk(**c) for c in state.get("retrieved", [])]
    decision = reason(state["subject"], state["body"], chunks)
    return {"decision": decision.model_dump()}


# --- the gate: routes on confidence AND action risk ---
def route_after_reason(state: TriageState) -> str:
    d = Decision(**state["decision"])
    if d.escalate or d.confidence < settings.confidence_threshold:
        return "escalation_review"
    if d.proposed_tool in RISKY_TOOLS:
        return "action_review"
    return "finalize"  # confident + safe tool (or no tool) -> auto-resolve


def escalation_review_node(state: TriageState) -> dict:
    """Hand an unresolved ticket to a human. Pauses the graph via interrupt()."""
    d = state["decision"]
    review = interrupt(
        {
            "kind": "escalation",
            "ticket_id": state["ticket_id"],
            "subject": state["subject"],
            "body": state["body"],
            "proposed_answer": d["answer"],
            "confidence": d["confidence"],
            "escalation_reason": d["escalation_reason"],
            "proposed_tool": d["proposed_tool"],
        }
    )
    return {
        "review_kind": "escalation",
        "review_action": review["action"],
        "review_edited_reply": review.get("edited_reply", ""),
        "review_note": review.get("note", ""),
    }


def action_review_node(state: TriageState) -> dict:
    """Ask a human to approve a confident-but-risky action (e.g. a refund)."""
    d = state["decision"]
    review = interrupt(
        {
            "kind": "action_approval",
            "ticket_id": state["ticket_id"],
            "subject": state["subject"],
            "body": state["body"],
            "proposed_answer": d["answer"],
            "confidence": d["confidence"],
            "proposed_tool": d["proposed_tool"],
            "proposed_tool_args_json": d["proposed_tool_args_json"],
        }
    )
    return {
        "review_kind": "action_approval",
        "review_action": review["action"],
        "review_edited_reply": review.get("edited_reply", ""),
        "review_note": review.get("note", ""),
    }


def route_after_review(state: TriageState) -> str:
    return "finalize" if state.get("review_action") in ("approve", "edit") else "finalize_reject"


def finalize_node(state: TriageState) -> dict:
    """Execute any approved tool, compose the reply, and set the disposition."""
    d = Decision(**state["decision"])
    kind = state.get("review_kind")  # None on the auto path
    reply = state.get("review_edited_reply") or d.answer

    tool_result: dict = {}
    # Escalations are handed to the human — the agent does not auto-run tools there.
    if d.proposed_tool != "none" and kind != "escalation":
        args = json.loads(d.proposed_tool_args_json or "{}")
        args.setdefault("email", state["customer_email"])
        tool_result = execute_tool(d.proposed_tool, args)

    if kind == "escalation":
        disposition = "escalated"
    elif d.proposed_tool != "none":
        disposition = "tool_resolved"
    else:
        disposition = "auto_resolved"

    return {"final_reply": reply, "tool_result": tool_result, "disposition": disposition}


def finalize_reject_node(state: TriageState) -> dict:
    return {
        "disposition": "rejected",
        "final_reply": "",
        "tool_result": {},
    }
