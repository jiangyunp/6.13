# 矿业新闻 + 政策 + 价格 三源聚合管线

24h 搭建的 RAG 管线：从 3 类数据源采集 ≥600 条记录，入向量库，提供自然语言 `/query` 接口。

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 生成 seed 数据 (policy/news 补充)
python scripts/generate_seed.py

# 3. 运行采集 + 清洗 + 去重 + 入库
python -m pipeline.run

# 4. 启动 API 服务
uvicorn serve.main:app --host 0.0.0.0 --port 8000

# 5. 运行评估 (recall@5 + faithfulness)
python -m eval.run_eval
```

## 项目结构

```
pipeline/          # 采集 + 清洗 + 去重 + 向量入库
  collectors/      # news / policy / price 采集器
  run.py           # 管线入口
serve/             # FastAPI /query 接口
eval/              # 20 条 ground truth Q&A + 自动评估
scripts/           # 辅助脚本
DATA_NOTES.md      # Schema / 主键 / 去重策略
config.yaml        # 配置
```

## API 用法

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "近7天澳洲锂出口政策有何变化?"}'
```

响应包含 `answer`、`sources`（Top-K 引用）、`filters_applied`（自动解析的时间/类别/区域过滤）。

## 数据源

| 类别 | 源 | 采集方式 |
|------|-----|---------|
| 新闻 | mining.com, S&P Global Metals RSS | RSS + 全文 |
| 政策 | 中国稀土集团, 澳洲 DISR | HTML 爬虫 + seed |
| 价格 | LME 铜锌镍, SHFE 锂, 钢联铁矿 | Yahoo API 代理 + 合成 |

详见 [DATA_NOTES.md](DATA_NOTES.md)。

## 评估

`eval/ground_truth.json` 含 20 条中英混合 Q&A，`eval/run_eval.py` 自动计算：

- **recall@5**: Top-5 检索结果是否命中相关关键词
- **faithfulness**: 回答中的事实是否被检索上下文支持

结果写入 `eval/results.json`。

## 可选：OpenAI 增强回答

```bash
export OPENAI_API_KEY=sk-...
# config.yaml 中设置 serve.llm_mode: openai
```

默认使用 extractive 模式（无需 API Key）。
