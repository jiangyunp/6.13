# 矿权日报 · Pilbara LITHIUM

> 生成时间: 2026-06-13 07:14 UTC  
> 用户请求: 给我生成一份关于 Pilbara 锂矿的今日简报

---

## 1. 新闻摘要

**1. Pilbara Minerals maintains strong spodumene output at Pilgangoora** (2026-06-13)
- Pilbara Minerals reported steady lithium spodumene concentrate production at Pilgangoora, Western Australia.
- 来源: [https://www.mining.com/?pilbara-lithium-output](https://www.mining.com/?pilbara-lithium-output)

**2. Australian lithium exports to China remain robust despite price volatility** (2026-06-12)
- Western Australia Pilbara region lithium producers continue shipping spodumene concentrate to Asian markets.
- 来源: [https://www.mining.com/?au-lithium-export](https://www.mining.com/?au-lithium-export)

## 2. 储量数据 (NI 43-101)

**项目**: Pilgangoora Lithium-Tantalum Project (Pilbara Minerals)
**合规标准**: Western Australia, NI 43-101 compliant

| 类别 | 吨位 | 品位 | 备注 |
|------|------|------|------|
| Indicated | 205.0 Mt | 1.19 % Li2O | 2400 kt LCE |
| Inferred | 52.0 Mt | 1.08 % Li2O | 560 kt LCE |

引用: [https://www.pilbaraminerals.com.au/investors/reports/](https://www.pilbaraminerals.com.au/investors/reports/)

> Representative public disclosure figures for demonstration; verify against latest technical report.

## 3. 价格走势

- **品种**: lithium (USD (LIT ETF proxy))
- **区间**: 2026-06-04 → 2026-06-12 (7 天)
- **起始价**: 83.27999877929688 → **最新价**: 82.37000274658203
- **涨跌幅**: ↓ -1.09%
- **区间高/低**: 83.56999969482422 / 76.36000061035156
- **今日收盘**: 82.37000274658203 (2026-06-12)
- 数据源: Yahoo Finance 代理 (LIT)

## 4. 风险提示

- 锂价与下游 EV 需求高度相关，需跟踪中国碳酸锂库存及政策变动。
- Pilbara 项目依赖海运出口，关注澳中贸易政策及运费波动。
- NI 43-101 资源量 ≠ 可采储量，生产决策需结合可行性研究 (PFS/DFS)。

## 5. 引用源

- [Pilbara Minerals maintains strong spodumene output at Pilgangoora](https://www.mining.com/?pilbara-lithium-output)
- [Australian lithium exports to China remain robust despite price volatility](https://www.mining.com/?au-lithium-export)
- [NI 43-101 报告](https://www.pilbaraminerals.com.au/investors/reports/)
- [mining.com RSS](https://www.mining.com/feed/)
- [Yahoo Finance](https://finance.yahoo.com/)

---

<details><summary>Agent 执行轨迹 (ReAct trace)</summary>

- **THOUGHT**: {'topic': '给我生成一份关于 Pilbara 锂矿的今日简报', 'commodity': 'lithium', 'region': 'Pilbara', 'search_query': 'Pilbara lithium spodumene', 'news_days': 7, 'price_days': 7, 'pdf_url': 'pilbara'}
- **ACTION**: mining-news-mcp.search(Pilbara lithium spodumene, 7)
- **ACTION**: mining-news-mcp.fetch_article(https://www.mining.com/?pilbara-lithium-output...)
- **ACTION**: mineral-pdf-mcp.extract_resources(pilbara)
- **ACTION**: lme-price-mcp.get_trend(lithium, 7)
- **ACTION**: lme-price-mcp.get_price(lithium, 2026-06-13)
- **OBSERVE**: Collected: news=2 articles, resources + trend + spot

</details>
