# Mining Intelligence Workspace

24h 矿业 AI 双题交付：**三源聚合 RAG 管线** + **矿权日报 MCP Agent**。

## 题 #1 — 矿业新闻 + 政策 + 价格三源聚合

从 mining.com / S&P Global、中国稀土集团 / 澳洲 DISR、LME/SHFE/钢联价格源采集 ≥600 条记录，入向量库，提供自然语言 `/query` 接口。

```bash
pip install -r requirements.txt
python scripts/generate_seed.py
python -m pipeline.run
uvicorn serve.main:app --host 0.0.0.0 --port 8000
python -m eval.run_eval
```

| 交付物 | 路径 |
|--------|------|
| 采集管线 | `pipeline/` |
| REST 接口 | `serve/` → `POST /query` |
| 评估 | `eval/` (20 Q&A, recall@5 + faithfulness) |
| 数据说明 | [DATA_NOTES.md](DATA_NOTES.md) |

**评估结果**: recall@5 = 0.90, faithfulness = 0.775

## 题 #2 — 矿权日报 MCP Agent

按 MCP 协议实现 3 个 server + 1 个 Agent client，生成 Markdown 矿权日报。

```bash
pip install -r requirements-mcp.txt
python -m agent.run_brief "给我生成一份关于 Pilbara 锂矿的今日简报" -o output/brief.md
```

| MCP Server | 工具 |
|------------|------|
| mining-news-mcp | `search`, `fetch_article` |
| mineral-pdf-mcp | `extract_resources` (NI 43-101) |
| lme-price-mcp | `get_price`, `get_trend` |

| 交付物 | 路径 |
|--------|------|
| MCP Servers | `mcp_servers/` |
| Agent 编排 | `agent/orchestrator.py` (ReAct) |
| Cursor/Claude 配置 | [mcp-config.json](mcp-config.json) |
| 5 分钟跑通 | [RUN.md](RUN.md) |
| Docker | `docker compose up brief-agent --build` |

## 项目结构

```
pipeline/          # 题 #1: 采集 + 清洗 + 去重 + 向量入库
serve/             # 题 #1: FastAPI /query
eval/              # 题 #1: 评估
mcp_servers/       # 题 #2: 3 个 MCP server
agent/             # 题 #2: 矿权日报 Agent
samples/           # NI 43-101 样例
scripts/           # 辅助脚本
config.yaml
DATA_NOTES.md
RUN.md
docker-compose.yml
mcp-config.json
```

## License

MIT
