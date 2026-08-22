"""Wire the nodes into a LangGraph state machine with a human-in-the-loop interrupt.

    retrieve -> reason -> (gate) ->  finalize                (auto-resolve)
                                 ->  action_review  -> (…)   (approve a risky action)
                                 ->  escalation_review -> (…) (hand off to a human)

The review nodes call interrupt(), which pauses the graph and persists state to the
checkpointer. A reviewer resumes it later with Command(resume=...), from either the
CLI or the Streamlit dashboard — the two share the SQLite checkpoint file.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from triage_agent.agent import nodes
from triage_agent.agent.state import TriageState
from triage_agent.config import REPO_ROOT

CHECKPOINT_PATH = REPO_ROOT / "triage_checkpoints.sqlite"


def get_checkpointer(path: Path = CHECKPOINT_PATH) -> SqliteSaver:
    conn = sqlite3.connect(str(path), check_same_thread=False)
    return SqliteSaver(conn)


def build_graph(checkpointer: SqliteSaver | None = None):
    g = StateGraph(TriageState)
    g.add_node("retrieve", nodes.retrieve_node)
    g.add_node("reason", nodes.reason_node)
    g.add_node("action_review", nodes.action_review_node)
    g.add_node("escalation_review", nodes.escalation_review_node)
    g.add_node("finalize", nodes.finalize_node)
    g.add_node("finalize_reject", nodes.finalize_reject_node)

    g.add_edge(START, "retrieve")
    g.add_edge("retrieve", "reason")
    g.add_conditional_edges(
        "reason",
        nodes.route_after_reason,
        ["finalize", "action_review", "escalation_review"],
    )
    for review in ("action_review", "escalation_review"):
        g.add_conditional_edges(
            review, nodes.route_after_review, ["finalize", "finalize_reject"]
        )
    g.add_edge("finalize", END)
    g.add_edge("finalize_reject", END)

    return g.compile(checkpointer=checkpointer or get_checkpointer())
