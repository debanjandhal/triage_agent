"""Ingest the markdown knowledge base into Qdrant.

Chunking strategy: split each article on markdown H2 (``## ``) headings, so each
chunk is a self-contained section that carries its article title and section
heading as metadata. Good enough for a support KB, and easy to reason about in
the eval.
"""

from __future__ import annotations

import uuid

from qdrant_client.models import Distance, PointStruct, VectorParams
from rich.console import Console

from triage_agent.config import settings
from triage_agent.knowledge.store import embed_texts, get_client

console = Console()


def _split_article(text: str) -> list[tuple[str, str]]:
    """Return (section_heading, section_body) pairs for one markdown article."""
    lines = text.splitlines()
    title = "Untitled"
    sections: list[tuple[str, list[str]]] = []
    current_heading = "Overview"
    current_body: list[str] = []

    for line in lines:
        if line.startswith("# ") and title == "Untitled":
            title = line[2:].strip()
        elif line.startswith("## "):
            if current_body:
                sections.append((current_heading, current_body))
            current_heading = line[3:].strip()
            current_body = []
        else:
            current_body.append(line)
    if current_body:
        sections.append((current_heading, current_body))

    chunks: list[tuple[str, str]] = []
    for heading, body in sections:
        body_text = "\n".join(body).strip()
        if body_text:
            chunks.append((f"{title} — {heading}", body_text))
    return chunks


def build_index() -> int:
    """(Re)build the collection from the knowledge_base directory. Returns chunk count."""
    kb_dir = settings.knowledge_base_dir
    files = sorted(kb_dir.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No .md files in {kb_dir}. Run scripts/seed_data.py first.")

    headings: list[str] = []
    bodies: list[str] = []
    payloads: list[dict] = []
    for path in files:
        for heading, body in _split_article(path.read_text()):
            headings.append(heading)
            bodies.append(body)
            payloads.append({"source": path.name, "heading": heading, "text": body})

    console.print(f"Embedding {len(bodies)} chunks from {len(files)} articles...")
    # Embed heading + body together so the section title contributes to the vector.
    vectors = embed_texts([f"{h}\n{b}" for h, b in zip(headings, bodies)])

    client = get_client()
    client.recreate_collection(
        collection_name=settings.qdrant_collection,
        vectors_config=VectorParams(size=settings.embedding_dim, distance=Distance.COSINE),
    )
    client.upsert(
        collection_name=settings.qdrant_collection,
        points=[
            PointStruct(id=str(uuid.uuid4()), vector=vec, payload=payload)
            for vec, payload in zip(vectors, payloads)
        ],
    )
    console.print(f"[green]Indexed {len(bodies)} chunks into '{settings.qdrant_collection}'.[/green]")
    return len(bodies)


if __name__ == "__main__":
    build_index()
