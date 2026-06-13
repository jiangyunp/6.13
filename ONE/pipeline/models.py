"""Unified document schema for all data sources."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SourceCategory(str, Enum):
    NEWS = "news"
    POLICY = "policy"
    PRICE = "price"


class MiningDocument(BaseModel):
    """Canonical record stored in vector DB."""

    doc_id: str = Field(description="Primary key: SHA256 of canonical dedup key")
    source_name: str
    category: SourceCategory
    title: str
    content: str
    url: str = ""
    published_at: datetime | None = None
    language: str = "en"
    metadata: dict[str, Any] = Field(default_factory=dict)

    @staticmethod
    def make_dedup_key(
        category: SourceCategory,
        source_name: str,
        title: str,
        url: str = "",
        published_at: datetime | None = None,
    ) -> str:
        """Build canonical dedup key."""
        date_part = published_at.strftime("%Y-%m-%d") if published_at else ""
        if category == SourceCategory.PRICE:
            # Price: dedup by source + symbol + date
            return f"{source_name}|{title}|{date_part}"
        # News/Policy: URL preferred, fallback title+date
        key = url.strip() if url.strip() else f"{title.strip()}|{date_part}"
        return f"{category.value}|{source_name}|{key}"

    @classmethod
    def from_raw(
        cls,
        *,
        source_name: str,
        category: SourceCategory,
        title: str,
        content: str,
        url: str = "",
        published_at: datetime | None = None,
        language: str = "en",
        metadata: dict[str, Any] | None = None,
    ) -> MiningDocument:
        dedup_key = cls.make_dedup_key(category, source_name, title, url, published_at)
        doc_id = hashlib.sha256(dedup_key.encode("utf-8")).hexdigest()
        return cls(
            doc_id=doc_id,
            source_name=source_name,
            category=category,
            title=title,
            content=content,
            url=url,
            published_at=published_at,
            language=language,
            metadata=metadata or {},
        )

    def to_storage_text(self) -> str:
        """Text blob used for embedding."""
        parts = [f"[{self.category.value.upper()}] {self.title}"]
        if self.published_at:
            parts.append(f"Date: {self.published_at.strftime('%Y-%m-%d')}")
        if self.metadata:
            meta_str = ", ".join(f"{k}={v}" for k, v in self.metadata.items() if v)
            if meta_str:
                parts.append(f"Meta: {meta_str}")
        parts.append(self.content)
        return "\n".join(parts)

    def to_dict(self) -> dict[str, Any]:
        return {
            "doc_id": self.doc_id,
            "source_name": self.source_name,
            "category": self.category.value,
            "title": self.title,
            "content": self.content,
            "url": self.url,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "language": self.language,
            "metadata": json.dumps(self.metadata, ensure_ascii=False),
        }
