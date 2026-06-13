# NI 43-101 资源抽取系统 - 快速参考卡

## 🚀 快速开始 (3 步)

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Keys
cp .env.example .env
# 编辑 .env 文件，填入 OPENAI_API_KEY 和 DASHSCOPE_API_KEY

# 3. 运行测试
python test_system.py
```

---

## 📖 常用命令

### 处理单个 PDF
```bash
python main.py --pdf-path data/samples/report.pdf \
               --output output/result.json
```

### 指定报告名称
```bash
python main.py --pdf-path report.pdf \
               --output result.json \
               --report-name "My Report"
```

### 批量处理
```bash
for pdf in data/samples/*.pdf; do
    python main.py --pdf-path "$pdf" \
                   --output "output/$(basename $pdf .pdf).json"
done
```

### 查看日志
```bash
# Linux/Mac
tail -f extraction.log

# Windows PowerShell
Get-Content extraction.log -Wait
```

---

## 🔑 关键配置

### `.env` 文件
```bash
# Extractor 模型 (三选一)
EXTRACTOR_MODEL=gpt-4o          # OpenAI (推荐)
# EXTRACTOR_MODEL=claude-3-opus  # Anthropic
# EXTRACTOR_MODEL=deepseek-chat  # DeepSeek

# Critic 模型 (二选一)
CRITIC_MODEL=qwen-max           # Qwen (推荐)
# CRITIC_MODEL=glm-4            # GLM

# 迭代设置
MAX_ITERATIONS=3                # 最大迭代次数
MIN_SCORE_THRESHOLD=8.0         # 通过阈值
```

### API Keys
- **OpenAI**: https://platform.openai.com/api-keys
- **Anthropic**: https://console.anthropic.com/settings/keys
- **DeepSeek**: https://platform.deepseek.com/api_keys
- **DashScope** (Qwen/GLM): https://dashscope.console.aliyun.com/apiKey

---

## 📊 输出格式

### 成功结果 (approved)
```json
{
  "report_name": "Report Name",
  "extraction_results": {
    "indicated_resources": [
      {
        "ore_tonnage_mt": 150.5,
        "grade_value": 1.25,
        "grade_unit": "g/t Au",
        "metal_content": 6050000,
        "metal_unit": "oz"
      }
    ],
    "inferred_resources": [...]
  },
  "quality_score": 9.2,
  "iteration_count": 2,
  "status": "approved",
  "critic_feedbacks": [...],
  "abstain_reason": null
}
```

### 弃权结果 (abstain)
```json
{
  "status": "abstain",
  "quality_score": 7.5,
  "iteration_count": 3,
  "abstain_reason": "经过 3 轮迭代后，最高评分仅为 7.5...",
  ...
}
```

---

## 🎯 工作流程

```
PDF 文件
   ↓
PDFParser (提取文本+表格)
   ↓
─────────────────────────────┐
│  Revise Loop (最多 3 轮)     │
│                             │
│  Extractor → Critic → Score │
│  ├─ ≥ 8? → ✅ APPROVED      │
│  └─ < 8? → 🔄 下一轮        │
─────────────────────────────┘
   ↓
FinalOutput (JSON)
```

---

## ❓ 常见问题

### Q1: API Key 配置错误
**A**: 检查 `.env` 文件，确保没有引号和多余空格
```bash
✅ 正确: OPENAI_API_KEY=sk-your-key
❌ 错误: OPENAI_API_KEY="sk-your-key"
```

### Q2: PDF 解析失败
**A**: 确保 PDF 包含可提取的文本和清晰的表格

### Q3: 评分一直低于阈值
**A**: 
- 降低 `MIN_SCORE_THRESHOLD` (如改为 7.0)
- 检查 PDF 质量
- 对比 Ground Truth

### Q4: 模块未找到
**A**: 重新安装依赖
```bash
pip install -r requirements.txt
```

---

## 📁 项目结构速览

```
Three/
├── agents/              # Extractor + CriticMaster
├── core/                # Models + PDF Parser + Revise Loop
├── config/              # Settings + Prompts
├── utils/               # Helper functions
├── data/ground_truth/   # 示例数据
├── main.py              # 主入口
├── test_system.py       # 测试脚本
└── docs/                # 5 个文档文件
```

---

## 📞 获取帮助

1. **快速安装**: 阅读 [INSTALL.md](INSTALL.md)
2. **详细用法**: 阅读 [USAGE.md](USAGE.md)
3. **交付清单**: 阅读 [DELIVERY_CHECKLIST.md](DELIVERY_CHECKLIST.md)
4. **项目结构**: 阅读 [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)
5. **查看日志**: `extraction.log`
6. **运行测试**: `python test_system.py`

---

## ⚡ 性能提示

- **首次运行**: 可能需要 1-2 分钟（加载模型）
- **后续运行**: 通常 30-60 秒/文件
- **网络要求**: 需要访问 OpenAI/阿里云 API
- **Token 限制**: PDF 文本截断至 10,000 字符

---

## 🎉 状态标识

| 状态 | 含义 | 退出码 |
|------|------|--------|
| ✅ approved | 抽取成功，质量达标 | 0 |
| ⚠️ abstain | 需要人工审核 | 2 |
| ❌ error | 处理出错 | 1 |

---

**祝您使用愉快！** 

*最后更新: 2026-06-13*
