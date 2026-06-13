"""Policy document collectors."""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from dateutil import parser as dateparser

from pipeline.cleaner import normalize_whitespace, truncate
from pipeline.http_client import RateLimitedClient
from pipeline.models import MiningDocument, SourceCategory

logger = logging.getLogger(__name__)


def _extract_links(soup: BeautifulSoup, base_url: str, pattern: str | None = None) -> list[tuple[str, str]]:
    links: list[tuple[str, str]] = []
    seen: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith("#") or href.startswith("javascript:"):
            continue
        full_url = urljoin(base_url, href)
        if full_url in seen:
            continue
        title = normalize_whitespace(a.get_text())
        if len(title) < 4:
            continue
        if pattern and not re.search(pattern, full_url + title, re.I):
            continue
        seen.add(full_url)
        links.append((title, full_url))
    return links


def _extract_page_content(html: str) -> tuple[str, str, datetime | None]:
    soup = BeautifulSoup(html, "lxml")

    title_el = soup.find("h1") or soup.find("title")
    title = normalize_whitespace(title_el.get_text()) if title_el else ""

    # Remove nav/footer noise
    for tag in soup.find_all(["script", "style", "nav", "footer", "header"]):
        tag.decompose()

    content_el = (
        soup.find("article")
        or soup.find("div", class_=re.compile(r"content|article|detail|news", re.I))
        or soup.find("main")
        or soup.body
    )
    content = normalize_whitespace(content_el.get_text()) if content_el else ""
    content = truncate(content)

    pub_date = None
    for sel in ["time", ".date", ".publish-date", ".news-date"]:
        el = soup.select_one(sel) if "." in sel or sel == "time" else None
        if el:
            raw = el.get("datetime") or el.get_text()
            try:
                pub_date = dateparser.parse(raw)
                if pub_date.tzinfo is None:
                    pub_date = pub_date.replace(tzinfo=timezone.utc)
                break
            except (ValueError, TypeError):
                pass

    return title, content, pub_date


def collect_china_re_group(
    client: RateLimitedClient,
    base_url: str,
    list_paths: list[str],
    max_pages: int = 20,
) -> list[MiningDocument]:
    """Scrape China Rare Earth Group news/policy pages."""
    docs: list[MiningDocument] = []
    all_links: list[tuple[str, str]] = []

    for path in list_paths:
        list_url = urljoin(base_url, path)
        try:
            html = client.get_text(list_url)
            soup = BeautifulSoup(html, "lxml")
            links = _extract_links(soup, base_url)
            all_links.extend(links[:max_pages])
        except Exception as e:
            logger.warning("Failed to fetch list %s: %s", list_url, e)
            continue

    seen_urls: set[str] = set()
    for title, url in all_links[:max_pages]:
        if url in seen_urls:
            continue
        seen_urls.add(url)
        try:
            html = client.get_text(url)
            page_title, content, pub_date = _extract_page_content(html)
            final_title = page_title or title
            if len(content) < 50:
                content = final_title
            docs.append(
                MiningDocument.from_raw(
                    source_name="china_re_group",
                    category=SourceCategory.POLICY,
                    title=final_title,
                    content=content,
                    url=url,
                    published_at=pub_date,
                    language="zh",
                    metadata={"region": "CN", "topic": "rare_earth"},
                )
            )
        except Exception as e:
            logger.debug("Skip %s: %s", url, e)

    logger.info("Collected %d policy docs from china_re_group", len(docs))
    return docs


def collect_au_disr(
    client: RateLimitedClient,
    base_url: str,
    list_paths: list[str],
    max_pages: int = 20,
) -> list[MiningDocument]:
    """Scrape Australia DISR critical minerals policy pages."""
    docs: list[MiningDocument] = []
    all_links: list[tuple[str, str]] = []

    for path in list_paths:
        list_url = urljoin(base_url, path)
        try:
            html = client.get_text(list_url)
            soup = BeautifulSoup(html, "lxml")
            # For strategy pages, treat the page itself as a document
            if "critical-minerals" in path or "critical-minerals" in list_url:
                title, content, pub_date = _extract_page_content(html)
                if content:
                    docs.append(
                        MiningDocument.from_raw(
                            source_name="au_disr_critical_minerals",
                            category=SourceCategory.POLICY,
                            title=title or "Australia Critical Minerals Strategy",
                            content=content,
                            url=list_url,
                            published_at=pub_date,
                            language="en",
                            metadata={"region": "AU", "topic": "critical_minerals"},
                        )
                    )
            links = _extract_links(
                soup, base_url, pattern=r"critical|mineral|resource|policy|strategy|news"
            )
            all_links.extend(links)
        except Exception as e:
            logger.warning("Failed to fetch %s: %s", list_url, e)

    seen_urls: set[str] = set()
    for title, url in all_links[:max_pages]:
        if url in seen_urls:
            continue
        seen_urls.add(url)
        try:
            html = client.get_text(url)
            page_title, content, pub_date = _extract_page_content(html)
            final_title = page_title or title
            if len(content) < 50:
                continue
            docs.append(
                MiningDocument.from_raw(
                    source_name="au_disr_critical_minerals",
                    category=SourceCategory.POLICY,
                    title=final_title,
                    content=content,
                    url=url,
                    published_at=pub_date,
                    language="en",
                    metadata={"region": "AU", "topic": "critical_minerals"},
                )
            )
        except Exception as e:
            logger.debug("Skip %s: %s", url, e)

    logger.info("Collected %d policy docs from au_disr", len(docs))
    return docs
