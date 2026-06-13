"""RAG query engine."""

from __future__ import annotations

import os
import re
from typing import Any

from pipeline.config import load_config
from pipeline.vector_store import VectorStore


def _parse_time_filter(query: str) -> int | None:
    """Extract time window from natural language query."""
    q = query.lower()
    m = re.search(r"近\s*(\d+)\s*天|last\s*(\d+)\s*days?", q)
    if m:
        return int(m.group(1) or m.group(2))
    if "近一周" in query or "past week" in q or "近7天" in query or "last week" in q:
        return 7
    if "近一个月" in query or "past month" in q or "近30天" in query:
        return 30
    return None


def _parse_category_filter(query: str) -> str | None:
    q = query.lower()
    if any(k in q for k in ["政策", "policy", "strategy", "export", "出口", "regulation"]):
        return "policy"
    if any(k in q for k in ["价格", "price", "lme", "铜", "锌", "镍", "锂", "铁矿", "copper", "zinc", "nickel", "lithium", "iron"]):
        return "price"
    if any(k in q for k in ["新闻", "news", "mining"]):
        return "news"
    return None


def _parse_region_filter(query: str) -> str | None:
    if any(k in query for k in ["澳洲", "澳大利亚", "australia", "au "]):
        return "AU"
    if any(k in query for k in ["中国", "china", "cn", "稀土"]):
        return "CN"
    return None


def _extractive_answer(query: str, hits: list[dict[str, Any]]) -> str:
    """Compose answer from top retrieved chunks without external LLM."""
    if not hits:
        return "未找到相关信息。请尝试调整问题或先运行 pipeline 采集数据。"

    parts: list[str] = []
    seen_titles: set[str] = set()

    for hit in hits[:5]:
        meta = hit.get("metadata", {})
        title = meta.get("title", "")
        if title in seen_titles:
            continue
        seen_titles.add(title)

        text = hit.get("text", "")
        # Extract most relevant sentences
        sentences = re.split(r"[。.!?\n]", text)
        relevant = []
        query_tokens = set(re.findall(r"[\w\u4e00-\u9fff]+", query.lower()))
        for sent in sentences:
            sent = sent.strip()
            if len(sent) < 10:
                continue
            sent_tokens = set(re.findall(r"[\w\u4e00-\u9fff]+", sent.lower()))
            overlap = len(query_tokens & sent_tokens)
            if overlap >= 1:
                relevant.append((overlap, sent))

        relevant.sort(key=lambda x: -x[0])
        excerpt = "。".join(s for _, s in relevant[:2]) if relevant else text[:300]

        pub = meta.get("published_at", "")
        source = meta.get("source_name", "")
        cat = meta.get("category", "")
        parts.append(f"【{cat}/{source}】{title} ({pub})\n{excerpt}")

    intro = f"根据 {len(parts)} 条相关记录，回答如下：\n\n"
    return intro + "\n\n".join(parts)


def _openai_answer(query: str, hits: list[dict[str, Any]]) -> str:
    """Optional OpenAI-backed answer generation."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return _extractive_answer(query, hits)

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        context = "\n---\n".join(h["text"][:600] for h in hits[:5])
        resp = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": "你是矿业领域助手。仅根据提供的上下文回答，不要编造。如果上下文不足，请说明。"},
                {"role": "user", "content": f"问题：{query}\n\n上下文：\n{context}"},
            ],
            temperature=0.1,
        )
        return resp.choices[0].message.content or _extractive_answer(query, hits)
    except Exception:
        return _extractive_answer(query, hits)


class QueryEngine:
    def __init__(self):
        self.config = load_config()
        self.store = VectorStore(self.config)

    def query(self, question: str, top_k: int | None = None) -> dict[str, Any]:
        k = top_k or self.config.serve.top_k
        days_back = _parse_time_filter(question)
        category = _parse_category_filter(question)
        region = _parse_region_filter(question)

        hits = self.store.query(
            query_text=question,
            top_k=k,
            category=category,
            days_back=days_back,
        )

        # Post-filter by region if specified
        if region:
            hits = [
                h for h in hits
                if h.get("metadata", {}).get("region") == region
                or region.lower() in h.get("text", "").lower()
                or (region == "AU" and "australia" in h.get("text", "").lower())
                or (region == "CN" and any(c in h.get("text", "") for c in "中国稀土"))
            ] or hits

        mode = self.config.serve.llm_mode
        if mode == "openai":
            answer = _openai_answer(question, hits)
        else:
            answer = _extractive_answer(question, hits)

        return {
            "question": question,
            "answer": answer,
            "sources": [
                {
                    "title": h["metadata"].get("title"),
                    "source_name": h["metadata"].get("source_name"),
                    "category": h["metadata"].get("category"),
                    "url": h["metadata"].get("url"),
                    "published_at": h["metadata"].get("published_at"),
                    "score": round(h["score"], 4),
                }
                for h in hits
            ],
            "filters_applied": {
                "days_back": days_back,
                "category": category,
                "region": region,
            },
        }
