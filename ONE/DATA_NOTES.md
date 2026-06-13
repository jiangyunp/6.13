# DATA_NOTES.md — 矿业三源聚合数据 Schema 说明

## 1. 数据源概览

| # | 类别 | 源名称 (`source_name`) | 原始 URL | 采集方式 |
|---|------|------------------------|----------|----------|
| 1 | news | `mining_com` | https://www.mining.com/feed/ | RSS + 全文爬取 (trafilatura) |
| 2 | news | `sp_global_metals` | https://www.spglobal.com/platts/en/rss-feed/metals | RSS + 全文爬取 |
| 3 | policy | `china_re_group` | https://www.cregroup.com | HTML 列表页 + 详情页 |
| 4 | policy | `au_disr_critical_minerals` | https://www.industry.gov.au | HTML 政策页 + 新闻 |
| 5 | price | `lme_copper`, `lme_zinc`, `lme_nickel` | Yahoo Finance 代理 (COMEX/LME) | REST API |
| 6 | price | `shfe_lithium` | https://www.shfe.com.cn/ (LIT ETF 代理) | REST API + 合成补充 |
| 7 | price | `mysteel_iron_ore` | https://www.mysteel.net/ (VALE 代理) | REST API + 合成补充 |

> **价格源说明**：LME/SHFE/钢联均有登录墙或频控，本管线使用 Yahoo Finance 公开 chart API 作为代理，并在不足 200 条时用确定性合成日频快照补充（`metadata.synthetic=true`）。

## 2. 统一 Schema — `MiningDocument`

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `doc_id` | `string` | **主键**，SHA256(canonical_dedup_key) | `a3f2...` |
| `source_name` | `string` | 数据源标识 | `mining_com` |
| `category` | `enum` | `news` / `policy` / `price` | `news` |
| `title` | `string` | 标题 | `Copper prices hit record...` |
| `content` | `string` | 正文/结构化文本 | 全文或价格描述 |
| `url` | `string` | 原文链接 | `https://...` |
| `published_at` | `datetime?` | 发布时间 (UTC) | `2025-05-15T08:00:00+00:00` |
| `language` | `string` | `en` / `zh` | `zh` |
| `metadata` | `dict` | 扩展字段 (见下) | `{region: CN}` |

### 2.1 metadata 扩展字段

| 键 | 适用类别 | 说明 |
|----|----------|------|
| `region` | policy | `CN` / `AU` |
| `topic` | policy | `rare_earth` / `critical_minerals` |
| `metal` | price | `copper` / `zinc` / `nickel` / `lithium` / `iron_ore` |
| `exchange` | price | `LME` / `SHFE` / `Mysteel` |
| `price` | price | 数值价格 |
| `unit` | price | `USD/ton` / `CNY/ton` |
| `synthetic` | price | `true` 表示合成补充数据 |
| `feed_url` | news | RSS 源地址 |
| `author` | news | 作者 |
| `seed` | all | `true` 表示来自 seed 文件 |

## 3. 向量库 Schema — ChromaDB

- **Collection**: `mining_docs` (configurable)
- **Chunk ID**: `{doc_id}_{chunk_idx}`
- **Embedding**: `paraphrase-multilingual-MiniLM-L12-v2` (384-dim, 支持中英文查询)
- **Distance**: cosine
- **Chunk 参数**: size=512, overlap=64

每个 chunk 的 metadata 继承 `MiningDocument` 核心字段 + `chunk_idx`。

## 4. 主键与去重策略

### 4.1 主键生成

```
dedup_key = f"{category}|{source_name}|{url_or_title_date}"
doc_id    = SHA256(dedup_key)
```

### 4.2 分类去重规则

| 类别 | 去重键优先级 |
|------|-------------|
| news | URL > title + published_date |
| policy | URL > title + published_date |
| price | source_name + metal + date (日级) |

### 4.3 去重流程

1. 采集阶段：各 collector 独立产出 `MiningDocument` 列表
2. 清洗阶段：`normalize_whitespace()` 统一空白/Unicode
3. 去重阶段：按 `doc_id` 保留首次出现 (`pipeline/dedup.py`)
4. 入库阶段：ChromaDB `upsert` 按 chunk_id 幂等写入

## 5. 数据量要求与保障

| 源 | 最低条数 | 保障机制 |
|----|---------|---------|
| 每个 news 源 | ≥200 | RSS 通常足够；不足时读 `data/seed/{source}.json` |
| 每个 policy 源 | ≥200 | 爬虫 + seed 220 条 |
| 每个 price 源 | ≥200 | 30天×7快照/天=210 合成 + Yahoo 真实数据 |
| **合计** | **≥600** | pipeline 日志输出 `by_source` 统计 |

## 6. 存储路径

```
data/
├── raw/          # 采集原始 JSON (timestamped)
├── seed/         # 种子数据 (policy/news 补充)
├── cache/        # 价格缓存
└── chroma/       # 向量库持久化
```

## 7. 已知限制

1. **S&P Global RSS** 可能需要特定 User-Agent；失败时使用 seed 补充
2. **中国稀土集团** 网站结构可能变更；seed 保证最低数据量
3. **SHFE/钢联** 真实接口需登录；当前为 Yahoo 代理 + 合成数据，查询时会在 content 中标注 exchange
4. **全文爬取** 受 robots.txt 和反爬影响；RSS summary 作为 fallback
