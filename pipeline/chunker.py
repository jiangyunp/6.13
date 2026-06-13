"""Text chunking for vector embedding."""

from __future__ import annotations

from pipeline.models import MiningDocument


def chunk_document(
    doc: MiningDocument,
    chunk_size: int = 512,
    chunk_overlap: int = 64,
) -> list[tuple[str, dict]]:
    """Split document into overlapping chunks. Returns (text, metadata) pairs."""
    text = doc.to_storage_text()
    if len(text) <= chunk_size:
        return [(text, _chunk_meta(doc, 0))]

    chunks: list[tuple[str, dict]] = []
    start = 0
    idx = 0
    while start < len(text):
        end = start + chunk_size
        chunk_text = text[start:end]
        chunks.append((chunk_text, _chunk_meta(doc, idx)))
        if end >= len(text):
            break
        start = end - chunk_overlap
        idx += 1
    return chunks


def _chunk_meta(doc: MiningDocument, chunk_idx: int) -> dict:
    meta = {
        "doc_id": doc.doc_id,
        "source_name": doc.source_name,
        "category": doc.category.value,
        "title": doc.title,
        "url": doc.url,
        "published_at": doc.published_at.isoformat() if doc.published_at else "",
        "language": doc.language,
        "chunk_idx": chunk_idx,
    }
    for key in ("region", "metal", "exchange", "topic", "price", "unit"):
        if key in doc.metadata and doc.metadata[key] is not None:
            meta[key] = str(doc.metadata[key])
    return meta
