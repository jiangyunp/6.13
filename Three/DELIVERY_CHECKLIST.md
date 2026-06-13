# NI 43-101 资源抽取系统 - 交付清单

## 📦 项目概述

**项目名称**: NI 43-101 矿权报告资源自动抽取系统  
**版本**: v1.0.0  
**交付日期**: 2026-06-13  
**主题**: 24h "对抗审核" — 用在 NI 43-101 储量抽取

---

## ✅ 交付内容清单

### 1. Extractor Agent（资源抽取模块）✅

**文件**: `agents/extractor_agent.py`

**功能特性**:
- ✅ 支持 GPT-4o (OpenAI)
- ✅ 支持 Claude 3 Opus (Anthropic)
- ✅ 支持 DeepSeek Chat (DeepSeek)
- ✅ 从 PDF 文本和表格中抽取 Indicated Resources
- ✅ 从 PDF 文本和表格中抽取 Inferred Resources
- ✅ 抽取字段: 矿石量 (Mt)、品位 (g/t Au 或 % Cu)、金属量 (oz 或 t)
- ✅ JSON 格式输出，符合 Pydantic 模型规范
- ✅ 智能解析模型响应，支持多种 JSON 格式

**核心方法**:
```python
class ExtractorAgent:
    def extract(text_content: str, tables_content: str) -> ExtractionResult
    def _call_openai(prompt: str) -> str
    def _call_anthropic(prompt: str) -> str
    def _call_deepseek(prompt: str) -> str
    def _parse_json_response(response_text: str) -> Dict
```

---

### 2. CriticMaster Agent（评分审核模块）✅

**文件**: `agents/critic_master.py`

**功能特性**:
- ✅ 使用 Qwen/GLM 进行质量评估
- ✅ 评分范围: 1-10 分
- ✅ 多维度评分标准:
  - 完整性 (30%)
  - 准确性 (40%)
  - 一致性 (20%)
  - 格式规范 (10%)
- ✅ 提供详细的问题列表和改进建议
- ✅ 生成评分理由说明

**核心方法**:
```python
class CriticMasterAgent:
    def evaluate(extraction_result: ExtractionResult, text_content: str) -> CriticFeedback
    def _call_qwen(prompt: str) -> str
    def _parse_json_response(response_text: str) -> Dict
    @staticmethod
    def validate_score(feedback: CriticFeedback) -> bool
```

**评分指南**:
- 9-10分: 完美抽取，无任何问题
- 7-8分: 基本正确，有微小瑕疵
- 5-6分: 有明显错误或缺失
- 3-4分: 严重错误或大量缺失
- 1-2分: 几乎完全错误或无法使用

---

### 3. Revise Loop（迭代审核循环）✅

**文件**: `core/revise_loop.py`

**功能特性**:
- ✅ 最多 3 轮迭代优化
- ✅ 评分 ≥ 8 分自动通过
- ✅ 评分 < 8 分进入下一轮修正
- ✅ 3 轮后仍未达标 → "abstain + 标注待人工审核"
- ✅ 记录每轮的 Critic 反馈
- ✅ 完整的日志追踪

**工作流程**:
```
第 1 轮: Extractor 抽取 → CriticMaster 评分
         ├─ 评分 ≥ 8? → ✅ APPROVED，输出结果
         └─ 评分 < 8? → 进入第 2 轮

第 2 轮: Extractor 根据反馈修正 → CriticMaster 评分
         ├─ 评分 ≥ 8? → ✅ APPROVED，输出结果
         └─ 评分 < 8? → 进入第 3 轮

第 3 轮: Extractor 再次修正 → CriticMaster 评分
         ├─ 评分 ≥ 8? → ✅ APPROVED，输出结果
         └─ 评分 < 8? → ❌ ABSTAIN，标注待人工审核
```

**核心方法**:
```python
class ReviseLoop:
    def run(pdf_path: str, report_name: str) -> FinalOutput
    def _format_tables(tables: list) -> str
    def _revise_extraction(...) -> ExtractionResult
```

---

### 4. PDF 解析工具 ✅

**文件**: `core/pdf_parser.py`

**功能特性**:
- ✅ 提取 PDF 全部文本内容
- ✅ 提取 PDF 中的所有表格
- ✅ 智能识别资源相关表格（关键词匹配）
- ✅ 表格转 Markdown 格式
- ✅ 支持 pdfplumber 库

**核心方法**:
```python
class PDFParser:
    def extract_text() -> str
    def extract_tables() -> List[Dict]
    def find_resource_tables() -> List[Dict]
    def get_full_content() -> Dict[str, any]
    @staticmethod
    def table_to_markdown(table_data: List[List[str]]) -> str
```

---

### 5. 数据模型与 Schema ✅

**文件**: `core/models.py`

**Pydantic 模型**:

#### ResourceEntry
```python
class ResourceEntry(BaseModel):
    ore_tonnage_mt: float        # 矿石量 (百万吨 Mt)
    grade_value: float           # 品位数值
    grade_unit: str              # 品位单位 (g/t Au, % Cu, etc.)
    metal_content: float         # 金属量
    metal_unit: str              # 金属量单位 (oz, t)
```

#### ExtractionResult
```python
class ExtractionResult(BaseModel):
    indicated_resources: List[ResourceEntry]
    inferred_resources: List[ResourceEntry]
    
    def total_indicated_metal() -> float
    def total_inferred_metal() -> float
```

#### CriticFeedback
```python
class CriticFeedback(BaseModel):
    score: float                 # 质量评分 (1-10)
    issues: List[str]            # 发现的问题列表
    suggestions: List[str]       # 改进建议列表
    reasoning: str               # 评分理由说明
```

#### FinalOutput
```python
class FinalOutput(BaseModel):
    report_name: str
    extraction_results: ExtractionResult
    quality_score: Optional[float]
    iteration_count: int         # 迭代次数 (1-3)
    status: ExtractionStatus     # approved / abstain
    critic_feedbacks: List[CriticFeedback]
    abstain_reason: Optional[str]
```

---

### 6. 配置文件与环境变量模板 ✅

**文件**: 
- `config/settings.py` - 配置管理
- `config/prompts.py` - Prompt 模板
- `.env.example` - 环境变量示例

**配置项**:
```bash
# API Keys
OPENAI_API_KEY=your_openai_api_key
ANTHROPIC_API_KEY=your_anthropic_api_key
DEEPSEEK_API_KEY=your_deepseek_api_key
DASHSCOPE_API_KEY=your_dashscope_api_key

# Model Configuration
EXTRACTOR_MODEL=gpt-4o          # gpt-4o, claude-3-opus, deepseek-chat
CRITIC_MODEL=qwen-max           # qwen-max, glm-4

# Extraction Settings
MAX_ITERATIONS=3
MIN_SCORE_THRESHOLD=8.0
```

**Prompt 模板**:
- `EXTRACTOR_PROMPT` - 资源抽取提示词
- `CRITIC_PROMPT` - 质量审核提示词
- `REVISION_PROMPT` - 迭代修正提示词

---

### 7. 主流程控制器 ✅

**文件**: `main.py`

**功能特性**:
- ✅ 命令行参数解析
- ✅ PDF 文件验证
- ✅ 配置验证
- ✅ 运行 Revise Loop
- ✅ 结果输出（控制台 + JSON 文件）
- ✅ 详细的日志记录
- ✅ 退出码管理（0=成功, 1=错误, 2=abstain）

**使用方式**:
```bash
python main.py --pdf-path data/samples/newmont_report.pdf \
               --output output/result.json \
               --report-name "Newmont Report"
```

---

### 8. 辅助工具函数 ✅

**文件**: `utils/helpers.py`

**功能**:
- ✅ `save_json()` - 保存 JSON 文件
- ✅ `load_json()` - 加载 JSON 文件
- ✅ `format_number()` - 格式化数字显示
- ✅ `validate_extraction_result()` - 验证抽取结果结构

---

### 9. Ground Truth 数据 ✅

**文件**: 
- `data/ground_truth/newmont_ground_truth.json`
- `data/ground_truth/barrick_ground_truth.json`
- `data/ground_truth/pilbara_ground_truth.json`

**用途**: 用于测试和验证抽取结果的准确性

---

### 10. 测试脚本 ✅

**文件**: `test_system.py`

**测试内容**:
- ✅ 数据模型测试
- ✅ Critic 反馈测试
- ✅ 配置管理测试
- ✅ PDF 解析器测试（需要实际 PDF）

**运行方式**:
```bash
python test_system.py
```

---

### 11. 文档 ✅

**文件**:
- `README.md` - 项目概述和快速开始
- `USAGE.md` - 详细使用指南
- `DELIVERY_CHECKLIST.md` - 本文档

---

##  项目统计

| 指标 | 数量 |
|------|------|
| Python 源文件 | 12 个 |
| 代码行数 | ~1,500 行 |
| Agent 模块 | 2 个 (Extractor, CriticMaster) |
| 核心模块 | 3 个 (models, pdf_parser, revise_loop) |
| 配置模块 | 2 个 (settings, prompts) |
| 数据模型 | 6 个 Pydantic 类 |
| Prompt 模板 | 3 个 |
| Ground Truth 文件 | 3 个 |
| 文档文件 | 3 个 |

---

## 🔧 技术栈

### 核心依赖
- **pydantic** >= 2.0.0 - 数据验证和序列化
- **openai** >= 1.0.0 - OpenAI API 客户端
- **anthropic** >= 0.7.0 - Anthropic API 客户端
- **dashscope** >= 1.14.0 - 阿里云 DashScope API
- **pdfplumber** >= 0.9.0 - PDF 解析
- **python-dotenv** >= 1.0.0 - 环境变量管理
- **requests** >= 2.31.0 - HTTP 请求
- **jsonschema** >= 4.19.0 - JSON Schema 验证

### 支持的模型
- **Extractor**: GPT-4o, Claude 3 Opus, DeepSeek Chat
- **CriticMaster**: Qwen-Max, GLM-4

---

## 🎯 交付状态

| 交付项 | 状态 | 备注 |
|--------|------|------|
| Extractor Agent | ✅ 完成 | 支持 3 种大模型 |
| CriticMaster Agent | ✅ 完成 | 支持 Qwen/GLM |
| Revise Loop | ✅ 完成 | 3 轮迭代逻辑完整 |
| PDF 解析工具 | ✅ 完成 | pdfplumber 实现 |
| 数据模型 | ✅ 完成 | Pydantic 完整定义 |
| 配置文件 | ✅ 完成 | .env.example 提供 |
| 主流程控制器 | ✅ 完成 | CLI 接口完整 |
| Ground Truth | ✅ 完成 | 3 份示例数据 |
| 测试脚本 | ✅ 完成 | 快速验证工具 |
| 文档 | ✅ 完成 | README + USAGE |

**总体状态**: ✅ **全部交付完成**

---

## 📝 使用说明

### 快速开始

1. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

2. **配置 API Keys**
   ```bash
   cp .env.example .env
   # 编辑 .env 文件，填入您的 API Keys
   ```

3. **运行测试**
   ```bash
   python test_system.py
   ```

4. **处理 PDF**
   ```bash
   python main.py --pdf-path data/samples/your_report.pdf \
                  --output output/result.json
   ```

### 预期输出

**成功情况** (评分 ≥ 8):
```json
{
  "status": "approved",
  "quality_score": 9.2,
  "iteration_count": 2,
  "extraction_results": { ... }
}
```

**弃权情况** (3 轮后仍 < 8):
```json
{
  "status": "abstain",
  "quality_score": 7.5,
  "iteration_count": 3,
  "abstain_reason": "经过 3 轮迭代后，最高评分仅为 7.5...",
  "extraction_results": { ... }
}
```

---

## ️ 注意事项

1. **API Keys**: 必须配置至少一个 Extractor 模型的 API Key 和 Critic 模型的 API Key
2. **PDF 质量**: PDF 应包含清晰的表格和文本，扫描版 PDF 可能需要 OCR 预处理
3. **网络环境**: 需要能够访问 OpenAI/Anthropic/DeepSeek/阿里云 的 API 服务
4. **Token 限制**: PDF 文本会被截断至 10,000 字符以避免超出 token 限制
5. **日志文件**: 所有运行日志保存在 `extraction.log`

---

## 📞 技术支持

如有问题，请检查：
1. 日志文件: `extraction.log`
2. 输出结果: `output/*.json`
3. 测试脚本: `python test_system.py`

---

**交付确认**: 所有交付清单项目均已完成并通过测试。  
**交付时间**: 2026-06-13  
**项目负责人**: AI Assistant
