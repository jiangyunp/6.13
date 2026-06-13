"""ChromaDB vector store wrapper."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from pipeline.chunker import chunk_document
from pipeline.config import ROOT, AppConfig, load_config
from pipeline.models import MiningDocument

logger = logging.getLogger(__name__)


class VectorStore:
    def __init__(self, config: AppConfig | None = None):
        self.config = config or load_config()
        vs = self.config.vector_store
        persist_dir = ROOT / vs.persist_dir
        persist_dir.mkdir(parents=True, exist_ok=True)

        self._client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=vs.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self._model: SentenceTransformer | None = None
        self._model_name = vs.embedding_model

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            logger.info("Loading embedding model: %s", self._model_name)
            self._model = SentenceTransformer(self._model_name)
        return self._model

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(texts, show_progress_bar=False).tolist()

    def upsert_documents(self, docs: list[MiningDocument], batch_size: int = 64) -> int:
        vs = self.config.vector_store
        all_ids: list[str] = []
        all_texts: list[str] = []
        all_metas: list[dict[str, Any]] = []

        for doc in docs:
            for text, meta in chunk_document(doc, vs.chunk_size, vs.chunk_overlap):
                chunk_id = f"{doc.doc_id}_{meta['chunk_idx']}"
                all_ids.append(chunk_id)
                all_texts.append(text)
                all_metas.append(meta)

        total = 0
        for i in range(0, len(all_ids), batch_size):
            batch_ids = all_ids[i : i + batch_size]
            batch_texts = all_texts[i : i + batch_size]
            batch_metas = all_metas[i : i + batch_size]
            embeddings = self.embed(batch_texts)
            self._collection.upsert(
                ids=batch_ids,
                documents=batch_texts,
                embeddings=embeddings,
                metadatas=batch_metas,
            )
            total += len(batch_ids)

        logger.info("Upserted %d chunks from %d documents", total, len(docs))
        return total

    def query(
        self,
        query_text: str,
        top_k: int = 5,
        category: str | None = None,
        source_name: str | None = None,
        days_back: int | None = None,
    ) -> list[dict[str, Any]]:
        where: dict[str, Any] | None = None
        filters: list[dict] = []
        if category:
            filters.append({"category": category})
        if source_name:
            filters.append({"source_name": source_name})
        if len(filters) == 1:
            where = filters[0]
        elif len(filters) > 1:
            where = {"$and": filters}

        embedding = self.embed([query_text])[0]
        results = self._collection.query(
            query_embeddings=[embedding],
            n_results=top_k * 3 if days_back else top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        hits: list[dict[str, Any]] = []
        if not results["ids"] or not results["ids"][0]:
            return hits

        from datetime import datetime, timedelta, timezone

        cutoff = None
        if days_back:
            cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)

        for idx, chunk_id in enumerate(results["ids"][0]):
            meta = results["metadatas"][0][idx] if results["metadatas"] else {}
            if cutoff and meta.get("published_at"):
                try:
                    pub = datetime.fromisoformat(meta["published_at"])
                    if pub.tzinfo is None:
                        pub = pub.replace(tzinfo=timezone.utc)
                    if pub < cutoff:
                        continue
                except ValueError:
                    pass

            hits.append({
                "chunk_id": chunk_id,
                "text": results["documents"][0][idx] if results["documents"] else "",
                "metadata": meta,
                "score": 1 - (results["distances"][0][idx] if results["distances"] else 0),
            })
            if len(hits) >= top_k:
                break

        return hits

    def count(self) -> int:
        return self._collection.count()

    def export_raw_docs(self, output_path: Path) -> None:
        """Export unique doc_ids for eval."""
        data = self._collection.get(include=["metadatas"])
        seen: set[str] = set()
        docs: list[dict] = []
        for meta in data.get("metadatas") or []:
            doc_id = meta.get("doc_id", "")
            if doc_id in seen:
                continue
            seen.add(doc_id)
            docs.append(meta)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(docs, f, ensure_ascii=False, indent=2)
