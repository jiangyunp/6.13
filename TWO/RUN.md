# RUN.md — 5 分钟跑通矿权日报 Agent

## 前置条件

- Python 3.12+
- 或 Docker + Docker Compose

## 方式 A：本地直接运行（推荐，最快）

```bash
# 1. 安装依赖 (~1 min)
pip install -r requirements-mcp.txt

# 2. 列出 3 个 MCP server 的全部工具 (~10 sec)
python -m agent.run_brief --list-tools

# 预期输出:
# [mining-news-mcp] search, fetch_article
# [mineral-pdf-mcp] extract_resources
# [lme-price-mcp] get_price, get_trend

# 3. 生成 Pilbara 锂矿今日简报 (~30 sec，含 Yahoo 行情请求)
python -m agent.run_brief "给我生成一份关于 Pilbara 锂矿的今日简报"

# 4. 保存 Markdown 到文件
python -m agent.run_brief "给我生成一份关于 Pilbara 锂矿的今日简报" -o output/brief.md
```

输出包含：**新闻摘要 + NI 43-101 储量 + 价格走势 + 风险提示 + 引用链接 + ReAct 执行轨迹**。

## 方式 B：Docker Compose（一条命令）

```bash
docker compose up brief-agent --build
```

简报写入 `./output/brief.md`。

如需同时暴露 3 个 MCP HTTP 服务（供外部客户端调试）：

```bash
docker compose up --build
```

| 服务 | 端口 | 工具 |
|------|------|------|
| mining-news-mcp | 8001 | search, fetch_article |
| mineral-pdf-mcp | 8002 | extract_resources |
| lme-price-mcp | 8003 | get_price, get_trend |

## 方式 C：接入 Claude Desktop / Cursor

1. 复制 `mcp-config.json` 到 MCP 配置目录：

   **Cursor**: 项目根目录已有 `mcp-config.json`，或在 Cursor Settings → MCP 中添加 3 个 server。

   **Claude Desktop** (Windows):
   ```
   %APPDATA%\Claude\claude_desktop_config.json
   ```
   合并 `mcp-config.json` 中的 `mcpServers` 块，并将 `cwd` 改为本项目绝对路径。

2. 重启 Claude Desktop / Cursor。

3. 在对话中直接调用工具，例如：
   - `search(query="Pilbara lithium", days=7)`
   - `extract_resources(pdf_url="pilbara")`
   - `get_trend(commodity="lithium", days=7)`

4. 或运行 Agent CLI 自动生成完整简报（方式 A）。

## 架构概览

```
用户 query
    │
    ▼
┌─────────────────────────────────┐
│  agent/orchestrator.py          │
│  Plan → Act → Observe → Render  │  (ReAct 风格)
└──────────┬──────────────────────┘
           │ MCP stdio
     ┌─────┼─────┐
     ▼     ▼     ▼
 mining  mineral  lme
 -news   -pdf    -price
  MCP     MCP     MCP
```

## 单独测试 MCP 工具

```bash
# 新闻搜索
python -c "
from mcp_servers.mining_news_mcp.server import search
print(search('Pilbara lithium', 7)[:500])
"

# 储量提取
python -c "
from mcp_servers.mineral_pdf_mcp.server import extract_resources
print(extract_resources('sample:pilbara_ni43101.txt')[:500])
"

# 价格趋势
python -c "
from mcp_servers.lme_price_mcp.server import get_trend
print(get_trend('lithium', 7)[:500])
"
```

## 常见问题

| 问题 | 解决 |
|------|------|
| `mcp` 模块找不到 | `pip install -r requirements-mcp.txt` |
| Yahoo 行情超时 | 检查网络；重试即可 |
| 政策/新闻源为空 | Agent 内置 Pilbara 锂矿 curated 新闻 fallback |
| PDF 解析无结果 | 使用 `pdf_url="pilbara"` 或 `sample:pilbara_ni43101.txt` |

## 目录结构

```
mcp_servers/
  mining_news_mcp/server.py   # search, fetch_article
  mineral_pdf_mcp/server.py   # extract_resources (NI 43-101)
  lme_price_mcp/server.py     # get_price, get_trend
agent/
  mcp_client_pool.py          # 多 MCP server 连接池
  orchestrator.py             # 矿权日报 Agent 主流程
  run_brief.py                # CLI 入口
samples/pilbara_ni43101.txt   # NI 43-101 样例
mcp-config.json               # Claude Desktop / Cursor 配置
docker-compose.yml
Dockerfile
```
