# NI 43-101 资源抽取系统 - 完整项目结构

```
Three/                                    # 项目根目录
│
├── 📄 main.py                            # 主入口文件 (137 行)
│   ─ CLI 参数解析、流程控制、结果输出
│
├── 📄 test_system.py                     # 快速测试脚本 (184 行)
│   └─ 验证数据模型、配置、PDF 解析器
│
├── 📄 requirements.txt                   # Python 依赖包列表
── 📄 .env.example                       # 环境变量示例模板
├──  .gitignore                         # Git 忽略规则
│
├──  agents/                            # Agent 模块
│   ├── 📄 __init__.py                    # 模块初始化
│   ├── 📄 extractor_agent.py             # Extractor Agent (180 行)
│   │   ├─ 支持 GPT-4o / Claude / DeepSeek
│   │   ├─ 从 PDF 抽取 Indicated/Inferred Resources
│   │   ─ JSON 响应解析
│   │
│   └── 📄 critic_master.py               # CriticMaster Agent (170 行)
│       ├─ 使用 Qwen/GLM 进行质量评估
│       ├─ 评分 1-10 分
│       └─ 提供问题和改进建议
│
├──  core/                              # 核心模块
│   ├── 📄 __init__.py                    # 模块初始化
│   │
│   ├──  models.py                      # 数据模型定义 (165 行)
│   │   ├─ ResourceEntry: 单个资源条目
│   │   ├─ ExtractionResult: 抽取结果
│   │   ├─ CriticFeedback: 审核反馈
│   │   ├─ ExtractionStatus: 状态枚举
│   │   └─ FinalOutput: 最终输出
│   │
│   ├── 📄 pdf_parser.py                  # PDF 解析工具 (152 行)
│   │   ├─ 提取 PDF 文本
│   │   ├─ 提取 PDF 表格
│   │   ├─ 智能识别资源表格
│   │   └─ 表格转 Markdown
│   │
│   └── 📄 revise_loop.py                 # 迭代审核循环 (281 行)
│       ├─ 最多 3 轮迭代
│       ├─ 评分 ≥ 8 通过
│       └─ 评分 < 8 进入 abstain
│
├── 📁 config/                            # 配置模块
│   ├── 📄 settings.py                    # 配置管理 (92 行)
│   │   ├─ API Keys 管理
│   │   ├─ 模型选择
│   │   └─ 阈值配置
│   │
│   ── 📄 prompts.py                     # Prompt 模板 (163 行)
│       ├─ EXTRACTOR_PROMPT: 抽取提示词
│       ├─ CRITIC_PROMPT: 审核提示词
│       └─ REVISION_PROMPT: 修正提示词
│
├──  utils/                             # 工具函数
│   ├── 📄 __init__.py                    # 模块初始化
│   │
│   └──  helpers.py                     # 辅助工具 (76 行)
│       ├─ save_json(): 保存 JSON
│       ├─ load_json(): 加载 JSON
│       ├─ format_number(): 格式化数字
│       └─ validate_extraction_result(): 验证结果
│
├── 📁 data/                              # 数据目录
│   ├── 📁 samples/                       # 示例 PDF 文件（需自行添加）
│   │   └─ *.pdf                          # Newmont/Barrick/Pilbara 报告
│   │
│   └── 📁 ground_truth/                  # Ground Truth JSON
│       ├── 📄 newmont_ground_truth.json  # Newmont 真实数据
│       ├── 📄 barrick_ground_truth.json  # Barrick 真实数据
│       └── 📄 pilbara_ground_truth.json  # Pilbara 真实数据
│
├── 📁 output/                            # 输出目录（运行时创建）
│   └── *.json                            # 抽取结果 JSON
│
├── 📄 README.md                          # 项目概述和快速开始 (114 行)
── 📄 USAGE.md                           # 详细使用指南 (249 行)
├── 📄 DELIVERY_CHECKLIST.md              # 交付清单 (412 行)
└── 📄 extraction.log                     # 运行日志（运行时生成）
```

## 📊 文件统计

| 类型 | 文件数 | 代码行数 |
|------|--------|----------|
| **Python 源文件** | 12 | ~1,500 |
| **配置文件** | 2 | ~250 |
| **文档文件** | 4 | ~775 |
| **数据文件** | 3 | ~100 |
| **总计** | 21 | ~2,625 |

## 🔑 核心文件说明

### 1. 主流程 (`main.py`)
- **功能**: CLI 入口，协调整个抽取流程
- **关键逻辑**: 
  ```python
  1. 解析命令行参数
  2. 验证 PDF 文件和配置
  3. 调用 ReviseLoop.run()
  4. 输出结果到控制台和 JSON 文件
  ```

### 2. Extractor Agent (`agents/extractor_agent.py`)
- **功能**: 调用大模型抽取资源数据
- **支持的模型**:
  - OpenAI GPT-4o
  - Anthropic Claude 3 Opus
  - DeepSeek Chat
- **关键方法**: `extract(text_content, tables_content)`

### 3. CriticMaster Agent (`agents/critic_master.py`)
- **功能**: 对抽取结果进行质量评估
- **支持的模型**:
  - 阿里云 Qwen-Max
  - 阿里云 GLM-4
- **关键方法**: `evaluate(extraction_result, text_content)`

### 4. Revise Loop (`core/revise_loop.py`)
- **功能**: 实现 3 轮迭代审核机制
- **工作流程**:
  ```
  第 1 轮: 初始抽取 → 评分 → ≥8? 通过 : 继续
  第 2 轮: 修正抽取 → 评分 → ≥8? 通过 : 继续
  第 3 轮: 再次修正 → 评分 → ≥8? 通过 : abstain
  ```
- **关键方法**: `run(pdf_path, report_name)`

### 5. PDF Parser (`core/pdf_parser.py`)
- **功能**: 解析 PDF 文件，提取文本和表格
- **关键技术**: pdfplumber
- **关键方法**: 
  - `extract_text()`: 提取全部文本
  - `extract_tables()`: 提取所有表格
  - `find_resource_tables()`: 智能识别资源表格

### 6. Data Models (`core/models.py`)
- **功能**: 定义所有数据结构
- **Pydantic 模型**:
  - `ResourceEntry`: 资源条目
  - `ExtractionResult`: 抽取结果
  - `CriticFeedback`: 审核反馈
  - `FinalOutput`: 最终输出

### 7. Prompts (`config/prompts.py`)
- **功能**: 定义所有 LLM 提示词模板
- **三个核心 Prompt**:
  - `EXTRACTOR_PROMPT`: 指导模型抽取数据
  - `CRITIC_PROMPT`: 指导模型进行评估
  - `REVISION_PROMPT`: 指导模型进行修正

## 🚀 数据流向

```
PDF 文件
    ↓
PDFParser.extract_text() + extract_tables()
    ↓
文本内容 + 表格内容 (Markdown)
    ↓
┌─────────────────────────────────────┐
│         Revise Loop (最多 3 轮)      │
│                                     │
│  第 N 轮:                           │
│  ├─ ExtractorAgent.extract()        │
│  │     ↓                            │
│  │  ExtractionResult                │
│  │     ↓                            │
│  └─ CriticMasterAgent.evaluate()    │
│         ↓                            │
│      CriticFeedback (score 1-10)    │
│         ↓                            │
│      score ≥ 8?                     │
│      ├─ Yes → APPROVED ✅           │
│      └─ No  → 继续下一轮            │
└─────────────────────────────────────┘
    ↓
FinalOutput (JSON)
    ↓
保存到 output/*.json
```

## 🎯 典型使用场景

### 场景 1: 单次抽取
```bash
python main.py --pdf-path data/samples/newmont_report.pdf \
               --output output/newmont.json
```

### 场景 2: 批量处理
```bash
for pdf in data/samples/*.pdf; do
    python main.py --pdf-path "$pdf" \
                   --output "output/$(basename $pdf .pdf).json"
done
```

### 场景 3: 自定义配置
```bash
# 编辑 .env 文件
EXTRACTOR_MODEL=claude-3-opus
CRITIC_MODEL=glm-4
MIN_SCORE_THRESHOLD=9.0

# 运行
python main.py --pdf-path report.pdf --output result.json
```

### 场景 4: 测试验证
```bash
# 运行快速测试
python test_system.py

# 对比 Ground Truth
python scripts/compare_with_ground_truth.py \
  --result output/result.json \
  --ground-truth data/ground_truth/newmont_ground_truth.json
```

## 📝 注意事项

1. **API Keys**: 必须在 `.env` 文件中配置
2. **PDF 质量**: 确保 PDF 包含清晰的表格和文本
3. **网络环境**: 需要访问各模型的 API 服务
4. **Token 限制**: PDF 文本会被截断至 10,000 字符
5. **日志追踪**: 所有操作记录在 `extraction.log`

## 🔄 扩展建议

1. **添加更多模型支持**: 在 `ExtractorAgent` 中添加新的模型适配器
2. **优化 PDF 解析**: 集成 OCR 工具处理扫描版 PDF
3. **增加可视化**: 添加 Web UI 或 Dashboard
4. **批量处理**: 支持多文件并行处理
5. **结果对比**: 自动与 Ground Truth 对比并生成报告
