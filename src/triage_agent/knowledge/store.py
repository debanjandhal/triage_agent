"""Shared vector-store plumbing: the FastEmbed model and the Qdrant client.

Embeddings run locally via FastEmbed (ONNX) — no API key needed. The Qdrant
client is either embedded/local (a folder on disk) or a server, chosen by
whether ``QDRANT_URL`` is set.
"""

from __future__ import annotations

import atexit
from functools import lru_cache

from fastembed import TextEmbedding
from qdrant_client import QdrantClient

from triage_agent.config import REPO_ROOT, settings


@lru_cache(maxsize=1)
def get_embedder() -> TextEmbedding:
    # First call downloads the ONNX model (~90MB) and caches it under ~/.cache.
    return TextEmbedding(model_name=settings.embedding_model)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts into dense vectors."""
    return [vec.tolist() for vec in get_embedder().embed(texts)]


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]


@lru_cache(maxsize=1)
def get_client() -> QdrantClient:
    if settings.qdrant_url:
        return QdrantClient(url=settings.qdrant_url)
    # Embedded mode: resolve relative paths against the repo root so it works
    # no matter which directory the process is launched from.
    path = settings.qdrant_local_path
    local_path = (REPO_ROOT / path) if not path.startswith("/") else path
    client = QdrantClient(path=str(local_path))
    # Embedded mode holds a file lock; close it cleanly at exit to avoid a noisy
    # "Python is likely shutting down" traceback from the client's __del__.
    atexit.register(client.close)
    return client
