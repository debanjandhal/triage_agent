"""Semantic retrieval over the Qdrant knowledge base."""

from __future__ import annotations

from dataclasses import dataclass

from triage_agent.config import settings
from triage_agent.knowledge.store import embed_query, get_client


@dataclass
class RetrievedChunk:
    text: str
    source: str
    heading: str
    score: float  # cosine similarity, 0..1


def retrieve(query: str, top_k: int | None = None) -> list[RetrievedChunk]:
    top_k = top_k or settings.retrieval_top_k
    hits = get_client().query_points(
        collection_name=settings.qdrant_collection,
        query=embed_query(query),
        limit=top_k,
        with_payload=True,
    ).points
    return [
        RetrievedChunk(
            text=h.payload["text"],
            source=h.payload["source"],
            heading=h.payload["heading"],
            score=h.score,
        )
        for h in hits
    ]


def format_context(chunks: list[RetrievedChunk]) -> str:
    """Render retrieved chunks as a numbered context block for the LLM prompt."""
    parts = []
    for i, c in enumerate(chunks, 1):
        parts.append(f"[{i}] Source: {c.source} — {c.heading}\n{c.text}")
    return "\n\n".join(parts)
