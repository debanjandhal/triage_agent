"""Graph state and the structured decision the LLM returns."""

from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field

ToolName = Literal["none", "lookup_subscription", "issue_refund", "send_password_reset"]
Disposition = Literal["auto_resolved", "tool_resolved", "escalated", "rejected", "pending_review"]


class Decision(BaseModel):
    """What the model proposes for a ticket. Flat schema so it validates under
    strict structured-output rules (no free-form dicts, all fields required)."""

    reasoning: str = Field(description="Brief internal reasoning; not shown to the customer.")
    answer: str = Field(description="Draft reply to the customer, grounded in the knowledge base.")
    confidence: float = Field(description="Self-assessed confidence in the answer, 0.0 to 1.0.")
    proposed_tool: ToolName = Field(description="An account action to take, or 'none'.")
    proposed_tool_args_json: str = Field(
        description='JSON object of arguments for the tool, e.g. {"email": "a@b.com"}. "{}" if none.'
    )
    escalate: bool = Field(description="True if a human must handle this ticket.")
    escalation_reason: str = Field(description="Why it needs a human, or empty string.")


class TriageState(TypedDict, total=False):
    # Inputs
    ticket_id: str
    subject: str
    body: str
    customer_email: str

    # Retrieval
    retrieved: list[dict]  # [{source, heading, text, score}]

    # Reasoning
    decision: dict  # a Decision, serialized

    # Outcome
    disposition: Disposition
    tool_result: dict
    final_reply: str

    # Human review (filled after the interrupt resumes)
    review_kind: Literal["escalation", "action_approval"]
    review_action: Literal["approve", "edit", "reject"]
    review_edited_reply: str
    review_note: str
