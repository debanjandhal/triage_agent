"""Agent-level metrics: auto-resolution rate and escalation precision/recall.

Runs every labeled ticket through the graph (leaving reviews paused — we score the
agent's *decision to escalate*, not the human's follow-up) and compares against the
`expected_disposition` labels in sample_tickets.jsonl.

    uv run python -m eval.metrics
"""

from __future__ import annotations

from rich.console import Console
from rich.table import Table

from triage_agent.agent.runner import get_ticket, load_tickets, run_ticket

console = Console()

# Which labels count as "should be escalated to a human".
ESCALATE_LABELS = {"escalate"}


def agent_escalated(snap: dict) -> bool:
    """True if the agent handed this ticket to a human as an escalation (not an
    action-approval, which is a gated auto-resolution)."""
    if snap["paused"]:
        return snap["review_payload"]["kind"] == "escalation"
    return snap["disposition"] == "escalated"


def evaluate() -> dict:
    tickets = load_tickets()
    rows = []
    tp = fp = fn = tn = 0
    auto_resolved = 0

    for t in tickets:
        snap = run_ticket(t)
        should_escalate = t.get("expected_disposition") in ESCALATE_LABELS
        did_escalate = agent_escalated(snap)

        if not did_escalate:
            auto_resolved += 1
        if did_escalate and should_escalate:
            tp += 1
        elif did_escalate and not should_escalate:
            fp += 1
        elif not did_escalate and should_escalate:
            fn += 1
        else:
            tn += 1

        rows.append((t["id"], t.get("expected_disposition"), "escalate" if did_escalate else "resolve"))

    n = len(tickets)
    auto_resolution_rate = auto_resolved / n if n else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0

    table = Table(title="Per-ticket")
    table.add_column("Ticket")
    table.add_column("Expected")
    table.add_column("Agent")
    for tid, exp, got in rows:
        mark = "✓" if (got == "escalate") == (exp in ESCALATE_LABELS) else "✗"
        table.add_row(tid, exp or "-", f"{got} {mark}")
    console.print(table)

    console.print(f"\n[bold]Auto-resolution rate:[/bold] {auto_resolution_rate:.0%} "
                  f"({auto_resolved}/{n} handled without escalation)")
    console.print(f"[bold]Escalation precision:[/bold] {precision:.0%}  "
                  f"[bold]recall:[/bold] {recall:.0%}  (tp={tp} fp={fp} fn={fn} tn={tn})")

    return {
        "auto_resolution_rate": auto_resolution_rate,
        "escalation_precision": precision,
        "escalation_recall": recall,
    }


if __name__ == "__main__":
    evaluate()
