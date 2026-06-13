"""Deduplication logic."""

from __future__ import annotations

from pipeline.models import MiningDocument


def deduplicate_documents(docs: list[MiningDocument]) -> list[MiningDocument]:
    """Keep first occurrence by doc_id (SHA256 of dedup key)."""
    seen: set[str] = set()
    result: list[MiningDocument] = []
    for doc in docs:
        if doc.doc_id in seen:
            continue
        seen.add(doc.doc_id)
        result.append(doc)
    return result
