"""Central settings, loaded from environment / .env."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo root = two levels up from this file (src/triage_agent/config.py -> repo).
REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Anthropic ---
    # Left unset here so the SDK's own resolution (ANTHROPIC_API_KEY, then an
    # `ant auth login` profile) applies. We only read it to warn if truly absent.
    anthropic_api_key: str | None = None
    triage_model: str = "claude-opus-4-8"

    # --- Vector DB ---
    # If qdrant_url is set, connect to that server; otherwise use embedded/local mode.
    qdrant_url: str | None = None
    qdrant_collection: str = "flowspace_kb"
    qdrant_local_path: str = "./qdrant_data"

    # --- Embeddings (FastEmbed, runs locally, no API key) ---
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dim: int = 384

    # --- Agent behavior ---
    confidence_threshold: float = 0.65
    retrieval_top_k: int = 4

    @property
    def data_dir(self) -> Path:
        return REPO_ROOT / "data"

    @property
    def knowledge_base_dir(self) -> Path:
        return self.data_dir / "knowledge_base"

    @property
    def tickets_path(self) -> Path:
        return self.data_dir / "tickets" / "sample_tickets.jsonl"


settings = Settings()
