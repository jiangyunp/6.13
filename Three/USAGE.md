# NI 43-101 资源抽取系统 - 使用指南

## 📋 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Keys

复制 `.env.example` 为 `.env` 并填写您的 API Keys：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```bash
# OpenAI API (GPT-4o)
OPENAI_API_KEY=sk-your-openai-api-key-here

# Anthropic API (Claude) - 可选
ANTHROPIC_API_KEY=sk-ant-your-anthropic-api-key-here

# DeepSeek API - 可选
DEEPSEEK_API_KEY=sk-your-deepseek-api-key-here

# Qwen/GLM API (阿里云 DashScope)
DASHSCOPE_API_KEY=sk-your-dashscope-api-key-here

# 模型选择
EXTRACTOR_MODEL=gpt-4o  # 或 claude-3-opus, deepseek-chat
CRITIC_MODEL=qwen-max   # 或 glm-4

# 抽取设置
MAX_ITERATIONS=3
MIN_SCORE_THRESHOLD=8.0
```

### 3. 运行抽取

```bash
# 基本用法
python main.py --pdf-path data/samples/newmont_report.pdf --output output/result.json

# 指定报告名称
python main.py --pdf-path data/samples/barrick_report.pdf \
               --output output/barrick.json \
               --report-name "Barrick Gold Report"
```

## 📁 项目结构

```
NI43_101_Extractor/
├── agents/                      # Agent 模块
│   ├── extractor_agent.py       # Extractor Agent - 资源抽取
│   └── critic_master.py         # CriticMaster Agent - 评分审核
├── core/                        # 核心模块
│   ├── models.py                # 数据模型定义
│   ├── pdf_parser.py            # PDF 解析工具
│   └── revise_loop.py           # 迭代审核循环
├── config/                      # 配置模块
│   ├── settings.py              # 配置管理
│   ── prompts.py               # Prompt 模板
├── utils/                       # 工具函数
│   ── helpers.py               # 辅助工具
├── data/                        # 数据目录
│   ├── samples/                 # 示例 PDF 文件（需自行添加）
│   └── ground_truth/            # Ground Truth JSON
├── main.py                      # 主入口
├── requirements.txt             # 依赖包
└── README.md                    # 本文档
```

## 🎯 核心功能

### 1. Extractor Agent（资源抽取）

支持多种大模型进行资源数据抽取：

- **GPT-4o** (OpenAI) - 推荐
- **Claude 3 Opus** (Anthropic)
- **DeepSeek Chat** (DeepSeek)

抽取字段：
- 矿石量 (Mt)
- 品位 (g/t Au, % Cu, % Li2O, etc.)
- 金属量 (oz, t)

### 2. CriticMaster Agent（质量审核）

使用 Qwen/GLM 对抽取结果进行严格审核：

- **完整性检查** (30%)
- **准确性验证** (40%)
- **一致性校验** (20%)
- **格式规范** (10%)

评分范围：1-10 分

### 3. Revise Loop（迭代优化）

自动执行最多 3 轮的抽取-审核-修正循环：

- ✅ **评分 ≥ 8**: 通过，输出最终结果
- ⚠️ **评分 < 8**: 继续下一轮优化
- ❌ **3 轮后仍 < 8**: 进入 abstain 状态，标注待人工审核

## 📊 输出格式

```json
{
  "report_name": "Newmont NI 43-101 Report",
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
    "inferred_resources": [
      {
        "ore_tonnage_mt": 80.2,
        "grade_value": 0.95,
        "grade_unit": "g/t Au",
        "metal_content": 2450000,
        "metal_unit": "oz"
      }
    ]
  },
  "quality_score": 9.2,
  "iteration_count": 2,
  "status": "approved",
  "critic_feedbacks": [
    {
      "score": 7.5,
      "issues": ["缺少第 2 个 Indicated 条目"],
      "suggestions": ["检查 Page 15 的表格"],
      "reasoning": "..."
    }
  ],
  "abstain_reason": null
}
```

## 🔧 高级配置

### 切换模型

在 `.env` 文件中修改：

```bash
# 使用 Claude 作为 Extractor
EXTRACTOR_MODEL=claude-3-opus

# 使用 GLM-4 作为 Critic
CRITIC_MODEL=glm-4
```

### 调整阈值

```bash
# 更严格的审核标准
MIN_SCORE_THRESHOLD=9.0

# 减少迭代次数
MAX_ITERATIONS=2
```

##  测试与验证

### 使用 Ground Truth 验证

```bash
# 运行抽取
python main.py --pdf-path data/samples/newmont_report.pdf \
               --output output/newmont_result.json

# 对比 Ground Truth
python scripts/compare_with_ground_truth.py \
  --result output/newmont_result.json \
  --ground-truth data/ground_truth/newmont_ground_truth.json
```

## 📝 日志查看

所有运行日志保存在 `extraction.log` 文件中：

```bash
# 实时查看日志
tail -f extraction.log

# 查看错误信息
grep ERROR extraction.log
```

## ⚠️ 常见问题

### 1. API Key 配置错误

**问题**: `缺少必要的 API Keys: OPENAI_API_KEY`

**解决**: 确保 `.env` 文件中正确配置了对应模型的 API Key

### 2. PDF 解析失败

**问题**: `提取 PDF 表格失败`

**解决**: 
- 检查 PDF 文件是否损坏
- 确认 PDF 中包含可提取的文本和表格
- 尝试使用其他 PDF 文件测试

### 3. 评分一直低于阈值

**问题**: 经过 3 轮迭代后仍无法达到 8 分

**解决**:
- 检查 PDF 质量，确保表格清晰可读
- 调整 `MIN_SCORE_THRESHOLD` 降低要求
- 手动检查 Ground Truth 是否正确

### 4. JSON 解析失败

**问题**: `无法从响应中解析 JSON`

**解决**:
- 检查网络连接是否稳定
- 尝试更换不同的模型
- 查看日志中的完整响应内容

## 📞 技术支持

如有问题，请查看：
- 日志文件: `extraction.log`
- 输出结果: `output/*.json`
- Ground Truth: `data/ground_truth/*.json`

## 📄 许可证

本项目仅供学习和研究使用。
