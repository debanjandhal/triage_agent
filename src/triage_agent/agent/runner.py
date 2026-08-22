"""Load tickets, run them through the graph, and inspect/resume paused reviews.

Both the CLI and the Streamlit dashboard call into here so they share one graph
definition and one checkpoint store.
"""

from __future__ import annotations

import json
from functools import lru_cache

from langgraph.types import Command
from rich.console import Console
from rich.table import Table

from triage_agent.agent.graph import build_graph
from triage_agent.config import settings

console = Console()


@lru_cache(maxsize=1)
def get_graph():
    return build_graph()


def load_tickets() -> list[dict]:
    lines = settings.tickets_path.read_text().splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def get_ticket(ticket_id: str) -> dict:
    for t in load_tickets():
        if t["id"] == ticket_id:
            return t
    raise KeyError(f"No ticket {ticket_id}")


def _initial_state(ticket: dict) -> dict:
    return {
        "ticket_id": ticket["id"],
        "subject": ticket["subject"],
        "body": ticket["body"],
        "customer_email": ticket["customer_email"],
    }


def _config(ticket_id: str) -> dict:
    return {"configurable": {"thread_id": ticket_id}}


def run_ticket(ticket: dict) -> dict:
    """Invoke the graph. Returns the resulting values (may be paused at a review)."""
    graph = get_graph()
    graph.invoke(_initial_state(ticket), _config(ticket["id"]))
    return snapshot(ticket["id"])


def snapshot(ticket_id: str) -> dict:
    """Read the current state: disposition, or the pending-review payload."""
    graph = get_graph()
    snap = graph.get_state(_config(ticket_id))
    values = snap.values
    paused = bool(snap.next)
    payload = snap.interrupts[0].value if (paused and snap.interrupts) else None
    return {
        "ticket_id": ticket_id,
        "paused": paused,
        "review_payload": payload,
        "disposition": values.get("disposition"),
        "final_reply": values.get("final_reply", ""),
        "tool_result": values.get("tool_result", {}),
        "decision": values.get("decision", {}),
    }


def pending_reviews() -> list[dict]:
    """Every ticket currently paused awaiting a human, with its review payload."""
    out = []
    for t in load_tickets():
        snap = snapshot(t["id"])
        if snap["paused"]:
            out.append(snap)
    return out


def resume(ticket_id: str, action: str, edited_reply: str = "", note: str = "") -> dict:
    """Resume a paused review with a human decision."""
    graph = get_graph()
    graph.invoke(
        Command(resume={"action": action, "edited_reply": edited_reply, "note": note}),
        _config(ticket_id),
    )
    return snapshot(ticket_id)


# --- CLI helpers ---
def _describe(snap: dict) -> str:
    if snap["paused"]:
        p = snap["review_payload"]
        return f"[yellow]PENDING ({p['kind']})[/yellow]"
    colors = {
        "auto_resolved": "green",
        "tool_resolved": "cyan",
        "escalated": "yellow",
        "rejected": "red",
    }
    d = snap["disposition"] or "?"
    return f"[{colors.get(d, 'white')}]{d}[/{colors.get(d, 'white')}]"


def run_ticket_by_id(ticket_id: str) -> None:
    snap = run_ticket(get_ticket(ticket_id))
    dec = snap["decision"]
    console.print(f"\n[bold]{ticket_id}[/bold]  {_describe(snap)}")
    if dec:
        console.print(f"  confidence: {dec.get('confidence')}  tool: {dec.get('proposed_tool')}")
    if snap["paused"]:
        console.print(f"  reason: {snap['review_payload'].get('escalation_reason', '(action approval)')}")
        console.print("  -> awaiting human review (open the dashboard, or resume via the API)")
    else:
        console.print(f"  reply: {snap['final_reply'][:200]}")
        if snap["tool_result"]:
            console.print(f"  tool_result: {snap['tool_result']}")


def run_all_tickets() -> None:
    table = Table(title="Triage results")
    table.add_column("Ticket")
    table.add_column("Disposition")
    table.add_column("Conf")
    table.add_column("Tool")
    table.add_column("Expected (label)")
    for t in load_tickets():
        snap = run_ticket(t)
        dec = snap["decision"]
        conf = f"{dec.get('confidence'):.2f}" if dec else "-"
        table.add_row(
            t["id"],
            _describe(snap),
            conf,
            dec.get("proposed_tool", "-") if dec else "-",
            t.get("expected_disposition", "-"),
        )
    console.print(table)
    console.print(
        "\n[dim]Rows marked PENDING are awaiting human review — resolve them in the dashboard.[/dim]"
    )
