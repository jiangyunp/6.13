"""RSS news collectors with full-text extraction."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import feedparser
import trafilatura

from pipeline.cleaner import clean_html_text, normalize_whitespace, truncate
from pipeline.http_client import RateLimitedClient
from pipeline.models import MiningDocument, SourceCategory

logger = logging.getLogger(__name__)


def _parse_date(entry: Any) -> datetime | None:
    for field in ("published_parsed", "updated_parsed"):
        tp = getattr(entry, field, None)
        if tp:
            try:
                return datetime(*tp[:6], tzinfo=timezone.utc)
            except (TypeError, ValueError):
                pass
    for field in ("published", "updated"):
        raw = getattr(entry, field, None)
        if raw:
            try:
                return parsedate_to_datetime(raw).astimezone(timezone.utc)
            except (TypeError, ValueError):
                pass
    return None


def _extract_full_text(client: RateLimitedClient, url: str, fallback: str) -> str:
    try:
        html = client.get_text(url)
        extracted = trafilatura.extract(html, include_comments=False, include_tables=True)
        if extracted and len(extracted) > 100:
            return normalize_whitespace(extracted)
    except Exception as e:
        logger.debug("Full-text fetch failed for %s: %s", url, e)
    # Fallback to RSS summary
    if fallback:
        return clean_html_text(fallback)
    return ""


def collect_rss_news(
    client: RateLimitedClient,
    source_name: str,
    feed_url: str,
    lookback_days: int = 30,
    fetch_full_text: bool = True,
    max_items: int = 300,
) -> list[MiningDocument]:
    """Collect news from RSS feed, optionally fetching full article text."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=lookback_days)
    docs: list[MiningDocument] = []

    logger.info("Fetching RSS: %s", feed_url)
    feed = feedparser.parse(feed_url)

    for entry in feed.entries[:max_items]:
        title = getattr(entry, "title", "").strip()
        if not title:
            continue

        url = getattr(entry, "link", "")
        published_at = _parse_date(entry)
        if published_at and published_at < cutoff:
            continue

        summary = getattr(entry, "summary", "") or getattr(entry, "description", "")
        content = summary
        if fetch_full_text and url:
            content = _extract_full_text(client, url, summary)

        if not content:
            content = title

        content = truncate(content)
        lang = "zh" if any("\u4e00" <= c <= "\u9fff" for c in title + content[:200]) else "en"

        docs.append(
            MiningDocument.from_raw(
                source_name=source_name,
                category=SourceCategory.NEWS,
                title=title,
                content=content,
                url=url,
                published_at=published_at,
                language=lang,
                metadata={"feed_url": feed_url, "author": getattr(entry, "author", "")},
            )
        )

    logger.info("Collected %d news items from %s", len(docs), source_name)
    return docs
