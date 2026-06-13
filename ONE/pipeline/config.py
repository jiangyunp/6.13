"""Load pipeline configuration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent


class PipelineConfig(BaseModel):
    lookback_days: int = 30
    min_records_per_source: int = 200
    request_delay_sec: float = 1.0
    user_agent: str = "Mozilla/5.0 (compatible; MiningPipelineBot/1.0)"


class VectorStoreConfig(BaseModel):
    collection_name: str = "mining_docs"
    persist_dir: str = "data/chroma"
    embedding_model: str = "paraphrase-multilingual-MiniLM-L12-v2"
    chunk_size: int = 512
    chunk_overlap: int = 64


class ServeConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000
    top_k: int = 5
    llm_mode: str = "extractive"


class AppConfig(BaseModel):
    pipeline: PipelineConfig = Field(default_factory=PipelineConfig)
    sources: dict[str, Any] = Field(default_factory=dict)
    vector_store: VectorStoreConfig = Field(default_factory=VectorStoreConfig)
    serve: ServeConfig = Field(default_factory=ServeConfig)


def load_config(path: Path | None = None) -> AppConfig:
    cfg_path = path or ROOT / "config.yaml"
    if not cfg_path.exists():
        return AppConfig()
    with open(cfg_path, encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    return AppConfig(**raw)
