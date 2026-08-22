"""The single LLM reasoning call: ticket + retrieved context -> structured Decision."""

from __future__ import annotations

import anthropic

from triage_agent.agent.state import Decision
from triage_agent.config import settings
from triage_agent.knowledge.retriever import RetrievedChunk, format_context
from triage_agent.tools.actions import TOOL_SPECS

SYSTEM_PROMPT = """You are a support triage agent for Flowspace, a SaaS project-management tool.

You are given a customer ticket and knowledge-base (KB) excerpts retrieved for it. Decide how to handle it.

Rules:
- Ground your answer ONLY in the provided KB excerpts. Never invent policy, prices, or steps.
- If the KB does not cover the question, or the request needs identity verification, involves
  legal/GDPR/billing-dispute handling, or an angry customer at risk of churn or chargeback,
  set escalate=true and explain why. Do not guess.
- You may propose exactly one account action (tool) when it is the right next step. Available tools:
{tools}
  Put its arguments in proposed_tool_args_json as a JSON object (use the customer's email).
  If no action is needed, set proposed_tool="none" and proposed_tool_args_json="{{}}".
- confidence (0..1) reflects how well the KB supports your answer AND how routine the request is.
  Be honest: unfamiliar or high-stakes tickets should score low.
- 'answer' is the reply you would send the customer if approved. Keep it concise and friendly.
"""


def _system() -> str:
    tools = "\n".join(f"  - {name}: {spec}" for name, spec in TOOL_SPECS.items())
    return SYSTEM_PROMPT.format(tools=tools)


def build_client() -> anthropic.Anthropic:
    """The shared Anthropic client.

    pydantic-settings reads .env into `settings` but does NOT export to os.environ,
    so the SDK's own resolution can't see a key that lives only in the file — pass
    it explicitly. With nothing in .env we fall back to the SDK's resolution
    (a real ANTHROPIC_API_KEY in the environment, then an `ant auth login` profile).
    """
    if settings.anthropic_api_key:
        return anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return anthropic.Anthropic()


def reason(subject: str, body: str, chunks: list[RetrievedChunk]) -> Decision:
    context = format_context(chunks) if chunks else "(no relevant KB articles found)"
    user = (
        f"Ticket subject: {subject}\n\n"
        f"Ticket body:\n{body}\n\n"
        f"Retrieved KB excerpts:\n{context}"
    )
    resp = build_client().messages.parse(
        model=settings.triage_model,
        max_tokens=1500,
        system=_system(),
        messages=[{"role": "user", "content": user}],
        output_format=Decision,
    )
    if resp.stop_reason == "refusal":
        # Safety refusal: never auto-act; force a human to look at it.
        return Decision(
            reasoning="Model declined to answer (safety refusal).",
            answer="",
            confidence=0.0,
            proposed_tool="none",
            proposed_tool_args_json="{}",
            escalate=True,
            escalation_reason="Model safety refusal — needs human review.",
        )
    return resp.parsed_output
