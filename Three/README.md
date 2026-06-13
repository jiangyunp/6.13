# NI 43-101 矿权报告资源抽取系统

基于多 Agent 协作的对抗审核机制，自动从 NI 43-101 PDF 报告中抽取 Indicated Resources 和 Inferred Resources 数据。

## 项目结构

```
NI43_101_Extractor/
├── agents/
│   ├── __init__.py
│   ├── extractor_agent.py      # Extractor Agent - 资源抽取
│   └── critic_master.py         # CriticMaster Agent - 评分审核
├── core/
│   ├── __init__.py
│   ├── models.py                # 数据模型定义
│   ├── pdf_parser.py            # PDF 解析工具
│   └── revise_loop.py           # 迭代审核循环
├── data/
│   ├── samples/                 # 示例 PDF 文件
│   └── ground_truth/            # Ground Truth JSON
├── config/
│   ├── settings.py              # 配置管理
│   └── prompts.py               # Prompt 模板
├── utils/
│   ├── __init__.py
│   └── helpers.py               # 辅助工具函数
├── main.py                      # 主入口
├── requirements.txt             # 依赖包
└── README.md                    # 本文档
```

## 核心功能

### 1. Extractor Agent
- 支持 GPT-4o / Claude / DeepSeek 等多种大模型
- 从 PDF 中抽取表格数据：矿石量 (Mt)、品位 (g/t Au 或 % Cu)、金属量 (oz 或 t)
- 智能识别 Indicated Resources 和 Inferred Resources 表格

### 2. CriticMaster Agent
- 使用 Qwen / GLM 等模型进行质量评估
- 对抽取结果进行 1-10 分评分
- 提供详细的改进建议

### 3. Revise Loop
- 最多 3 轮迭代优化
- 评分 ≥ 8 分通过
- 评分 < 8 分进入 "abstain + 标注待人工审核"

## 安装

```bash
pip install -r requirements.txt
```

## 配置

创建 `.env` 文件并配置 API Keys：

```bash
# OpenAI API (GPT-4o)
OPENAI_API_KEY=your_openai_api_key

# Anthropic API (Claude)
ANTHROPIC_API_KEY=your_anthropic_api_key

# DeepSeek API
DEEPSEEK_API_KEY=your_deepseek_api_key

# Qwen/GLM API (阿里云 DashScope)
DASHSCOPE_API_KEY=your_dashscope_api_key
```

## 使用

```bash
python main.py --pdf-path data/samples/newmont_report.pdf --output output/result.json
```

## 输出格式

```json
{
  "report_name": "Newmont NI 43-101 Report",
  "extraction_results": {
    "indicated_resources": [
      {
        "ore_tonnage_mt": 150.5,
        "grade_gpt_au": 1.25,
        "metal_content_oz": 6050000
      }
    ],
    "inferred_resources": [
      {
        "ore_tonnage_mt": 80.2,
        "grade_gpt_au": 0.95,
        "metal_content_oz": 2450000
      }
    ]
  },
  "quality_score": 9.2,
  "iteration_count": 2,
  "status": "approved"
}
```

## 交付清单

- ✅ Extractor Agent: 调强模型抽取模块
- ✅ CriticMaster Agent: 评分挑刺模块  
- ✅ Revise Loop: 3轮迭代审核逻辑
- ✅ PDF 解析工具
- ✅ 数据模型与 Schema
- ✅ 配置文件与环境变量模板
