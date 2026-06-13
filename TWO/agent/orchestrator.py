"""矿权日报 Agent — Plan-Execute-ReAct orchestrator over 3 MCP servers."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from agent.mcp_client_pool import MCPClientPool


class MiningDailyBriefAgent:
    """
    ReAct-inspired agent:
      1. THOUGHT  — parse user intent (topic, commodity, region, horizon)
      2. ACTION   — call MCP tools across news / pdf / price servers
      3. OBSERVE  — collect structured JSON from each tool
      4. SYNTHESIZE — render Markdown brief with citations
    """

    def __init__(self, pool: MCPClientPool) -> None:
        self.pool = pool
        self.trace: list[dict[str, str]] = []

    def _think(self, query: str) -> dict[str, Any]:
        q = query.lower()
        commodity = "lithium"
        if any(k in q for k in ("铜", "copper", "cu")):
            commodity = "copper"
        elif any(k in q for k in ("锌", "zinc")):
            commodity = "zinc"
        elif any(k in q for k in ("镍", "nickel")):
            commodity = "nickel"
        elif any(k in q for k in ("铁", "iron", "铁矿")):
            commodity = "iron_ore"
        elif any(k in q for k in ("金", "gold")):
            commodity = "gold"

        region = "Pilbara" if any(k in q for k in ("pilbara", "pilgangoora", "西澳")) else ""
        search_query = query
        if "pilbara" in q or "pilgangoora" in q:
            search_query = "Pilbara lithium spodumene"
        elif "锂" in query:
            search_query = "lithium mining Australia"

        days = 7
        m = re.search(r"(\d+)\s*天", query)
        if m:
            days = int(m.group(1))

        pdf_url = "sample:pilbara_ni43101.txt"
        if "pilbara" in q or "锂" in query:
            pdf_url = "pilbara"

        plan = {
            "topic": query,
            "commodity": commodity,
            "region": region or "Western Australia",
            "search_query": search_query,
            "news_days": days,
            "price_days": days,
            "pdf_url": pdf_url,
        }
        self.trace.append({"phase": "THOUGHT", "content": str(plan)})
        return plan

    async def _act(self, plan: dict[str, Any]) -> dict[str, Any]:
        observations: dict[str, Any] = {}

        self.trace.append({"phase": "ACTION", "content": f"mining-news-mcp.search({plan['search_query']}, {plan['news_days']})"})
        observations["news"] = await self.pool.call(
            "mining-news-mcp", "search", {"query": plan["search_query"], "days": plan["news_days"]}
        )

        # Fetch top article full text if available
        articles = (observations.get("news") or {}).get("articles", [])
        if articles:
            top_url = articles[0].get("url", "")
            if top_url.startswith("http"):
                self.trace.append({"phase": "ACTION", "content": f"mining-news-mcp.fetch_article({top_url[:60]}...)"})
                observations["top_article"] = await self.pool.call(
                    "mining-news-mcp", "fetch_article", {"url": top_url}
                )

        self.trace.append({"phase": "ACTION", "content": f"mineral-pdf-mcp.extract_resources({plan['pdf_url']})"})
        observations["resources"] = await self.pool.call(
            "mineral-pdf-mcp", "extract_resources", {"pdf_url": plan["pdf_url"]}
        )

        self.trace.append({"phase": "ACTION", "content": f"lme-price-mcp.get_trend({plan['commodity']}, {plan['price_days']})"})
        observations["trend"] = await self.pool.call(
            "lme-price-mcp", "get_trend", {"commodity": plan["commodity"], "days": plan["price_days"]}
        )

        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self.trace.append({"phase": "ACTION", "content": f"lme-price-mcp.get_price({plan['commodity']}, {today})"})
        observations["spot"] = await self.pool.call(
            "lme-price-mcp", "get_price", {"commodity": plan["commodity"], "date": today}
        )

        self.trace.append({"phase": "OBSERVE", "content": f"Collected: news={len(articles)} articles, resources + trend + spot"})
        return observations

    def _synthesize(self, plan: dict[str, Any], obs: dict[str, Any]) -> str:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        lines: list[str] = [
            f"# 矿权日报 · {plan['region']} {plan['commodity'].upper()}",
            f"",
            f"> 生成时间: {now}  ",
            f"> 用户请求: {plan['topic']}",
            f"",
            "---",
            "",
            "## 1. 新闻摘要",
            "",
        ]

        news = obs.get("news") or {}
        articles = news.get("articles", [])
        if articles:
            for i, art in enumerate(articles[:5], 1):
                pub = (art.get("published_at") or "")[:10]
                lines.append(f"**{i}. {art.get('title', 'Untitled')}** ({pub})")
                lines.append(f"- {art.get('summary', '')[:300]}")
                lines.append(f"- 来源: [{art.get('url', '#')}]({art.get('url', '#')})")
                lines.append("")
        else:
            lines.append("_暂无匹配新闻，请扩大搜索范围。_")
            lines.append("")

        lines.extend(["## 2. 储量数据 (NI 43-101)", ""])
        res = obs.get("resources") or {}
        if "resources" in res and isinstance(res["resources"], list):
            project = res.get("project", res.get("pdf_url", "Unknown Project"))
            lines.append(f"**项目**: {project}")
            if res.get("jurisdiction"):
                lines.append(f"**合规标准**: {res['jurisdiction']}")
            lines.append("")
            lines.append("| 类别 | 吨位 | 品位 | 备注 |")
            lines.append("|------|------|------|------|")
            for r in res["resources"]:
                if "tonnes_mt" in r:
                    lines.append(f"| {r['category']} | {r['tonnes_mt']} Mt | {r.get('grade_li2o_pct', '-')} % Li2O | {r.get('contained_lce_kt', '-')} kt LCE |")
                else:
                    lines.append(f"| {r.get('category', '-')} | {r.get('tonnes_raw', r.get('tonnes', '-'))} | {r.get('grade_pct', '-')} | {r.get('context', '')[:40]} |")
            if res.get("source_url"):
                lines.append(f"\n引用: [{res['source_url']}]({res['source_url']})")
            if res.get("notes"):
                lines.append(f"\n> {res['notes']}")
        elif res.get("fallback"):
            fb = res["fallback"]
            lines.append(f"**项目**: {fb.get('project', 'N/A')}")
            lines.append("| 类别 | 吨位 (Mt) | 品位 (% Li2O) |")
            lines.append("|------|-----------|---------------|")
            for r in fb.get("resources", []):
                lines.append(f"| {r['category']} | {r['tonnes_mt']} | {r['grade_li2o_pct']} |")
        lines.append("")

        lines.extend(["## 3. 价格走势", ""])
        trend = obs.get("trend") or {}
        spot = obs.get("spot") or {}
        if trend:
            lines.append(f"- **品种**: {trend.get('commodity', plan['commodity'])} ({trend.get('unit', '')})")
            lines.append(f"- **区间**: {trend.get('start_date')} → {trend.get('end_date')} ({trend.get('days')} 天)")
            lines.append(f"- **起始价**: {trend.get('start_price')} → **最新价**: {trend.get('end_price')}")
            chg = trend.get("change_pct", 0)
            arrow = "↑" if chg > 0 else "↓" if chg < 0 else "→"
            lines.append(f"- **涨跌幅**: {arrow} {chg}%")
            lines.append(f"- **区间高/低**: {trend.get('period_high')} / {trend.get('period_low')}")
        if spot:
            lines.append(f"- **今日收盘**: {spot.get('price')} ({spot.get('date')})")
        lines.append(f"- 数据源: Yahoo Finance 代理 ({trend.get('symbol', '')})")
        lines.append("")

        lines.extend(["## 4. 风险提示", ""])
        risks = self._assess_risks(plan, obs)
        for r in risks:
            lines.append(f"- {r}")
        lines.append("")

        lines.extend(["## 5. 引用源", ""])
        refs: list[str] = []
        for art in articles[:5]:
            u = art.get("url")
            if u:
                refs.append(f"- [{art.get('title', u)}]({u})")
        if res.get("source_url"):
            refs.append(f"- [NI 43-101 报告]({res['source_url']})")
        refs.append("- [mining.com RSS](https://www.mining.com/feed/)")
        refs.append("- [Yahoo Finance](https://finance.yahoo.com/)")
        lines.extend(refs)
        lines.append("")

        lines.extend(["---", "", "<details><summary>Agent 执行轨迹 (ReAct trace)</summary>", ""])
        for step in self.trace:
            lines.append(f"- **{step['phase']}**: {step['content']}")
        lines.extend(["", "</details>", ""])

        return "\n".join(lines)

    def _assess_risks(self, plan: dict[str, Any], obs: dict[str, Any]) -> list[str]:
        risks: list[str] = []
        trend = obs.get("trend") or {}
        chg = trend.get("change_pct", 0)
        if chg < -5:
            risks.append(f"{plan['commodity']} 近 {plan['price_days']} 天下跌 {abs(chg)}%，关注成本线压力与项目融资环境。")
        elif chg > 5:
            risks.append(f"{plan['commodity']} 短期涨幅 {chg}%，注意价格回调及库存累积风险。")

        risks.append("锂价与下游 EV 需求高度相关，需跟踪中国碳酸锂库存及政策变动。")
        risks.append("Pilbara 项目依赖海运出口，关注澳中贸易政策及运费波动。")
        risks.append("NI 43-101 资源量 ≠ 可采储量，生产决策需结合可行性研究 (PFS/DFS)。")
        if not (obs.get("news") or {}).get("articles"):
            risks.append("新闻数据不足，建议人工复核最新公告与交易所披露。")
        return risks

    async def run(self, query: str) -> str:
        plan = self._think(query)
        observations = await self._act(plan)
        return self._synthesize(plan, observations)
