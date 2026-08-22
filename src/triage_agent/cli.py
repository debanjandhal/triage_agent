"""Command-line entry point: search the KB, or run tickets through the agent."""

from __future__ import annotations

import argparse

from rich.console import Console

console = Console()


def _cmd_search(query: str) -> None:
    from triage_agent.knowledge.retriever import retrieve

    for c in retrieve(query):
        console.print(f"[bold]{c.score:.3f}[/bold]  {c.source} — {c.heading}")
        console.print(f"  {c.text[:160].strip()}...\n")


def _cmd_ingest() -> None:
    from triage_agent.knowledge.ingest import build_index

    build_index()


def _cmd_run(ticket_id: str) -> None:
    from triage_agent.agent.runner import run_ticket_by_id

    run_ticket_by_id(ticket_id)


def _cmd_run_all() -> None:
    from triage_agent.agent.runner import run_all_tickets

    run_all_tickets()


def main() -> None:
    parser = argparse.ArgumentParser(prog="triage", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Semantic search over the knowledge base")
    p_search.add_argument("query", nargs="+")

    sub.add_parser("ingest", help="(Re)build the vector index from data/knowledge_base")

    p_run = sub.add_parser("run", help="Run one ticket through the agent")
    p_run.add_argument("ticket_id")

    sub.add_parser("run-all", help="Run every sample ticket and print a summary")

    args = parser.parse_args()
    if args.command == "search":
        _cmd_search(" ".join(args.query))
    elif args.command == "ingest":
        _cmd_ingest()
    elif args.command == "run":
        _cmd_run(args.ticket_id)
    elif args.command == "run-all":
        _cmd_run_all()


if __name__ == "__main__":
    main()
