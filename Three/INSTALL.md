# NI 43-101 资源抽取系统 - 快速安装指南

## 🚀 5 分钟快速开始

### 步骤 1: 安装 Python 依赖 (1 分钟)

```bash
pip install -r requirements.txt
```

**预期输出**:
```
Successfully installed pydantic-2.x.x python-dotenv-1.x.x pypdf2-3.x.x ...
```

---

### 步骤 2: 配置 API Keys (2 分钟)

#### 2.1 复制环境变量模板

```bash
# Windows PowerShell
Copy-Item .env.example .env

# Linux/Mac
cp .env.example .env
```

#### 2.2 编辑 `.env` 文件

打开 `.env` 文件，填入您的 API Keys：

```bash
# === 必需配置 ===

# OpenAI API Key (如果使用 GPT-4o)
# 获取地址: https://platform.openai.com/api-keys
OPENAI_API_KEY=sk-your-openai-api-key-here

# 阿里云 DashScope API Key (用于 Qwen/GLM)
# 获取地址: https://dashscope.console.aliyun.com/apiKey
DASHSCOPE_API_KEY=sk-your-dashscope-api-key-here


# === 可选配置 ===

# Anthropic API Key (如果使用 Claude)
# 获取地址: https://console.anthropic.com/settings/keys
ANTHROPIC_API_KEY=sk-ant-your-anthropic-api-key-here

# DeepSeek API Key (如果使用 DeepSeek)
# 获取地址: https://platform.deepseek.com/api_keys
DEEPSEEK_API_KEY=sk-your-deepseek-api-key-here


# === 模型选择 ===

# Extractor 模型 (三选一)
EXTRACTOR_MODEL=gpt-4o          # 推荐: 使用 OpenAI
# EXTRACTOR_MODEL=claude-3-opus  # 或: 使用 Anthropic
# EXTRACTOR_MODEL=deepseek-chat  # 或: 使用 DeepSeek

# Critic 模型 (二选一)
CRITIC_MODEL=qwen-max           # 推荐: 使用 Qwen
# CRITIC_MODEL=glm-4            # 或: 使用 GLM


# === 抽取设置 ===

MAX_ITERATIONS=3                # 最大迭代次数 (1-3)
MIN_SCORE_THRESHOLD=8.0         # 通过阈值 (1.0-10.0)
```

**💡 提示**: 
- 至少需要配置 `OPENAI_API_KEY` (或其他 Extractor 模型) 和 `DASHSCOPE_API_KEY`
- 如果不确定使用哪个模型，保持默认配置即可

---

### 步骤 3: 验证配置 (1 分钟)

运行测试脚本验证配置是否正确：

```bash
python test_system.py
```

**预期输出**:
```
======================================================================
 NI 43-101 资源抽取系统 - 快速测试
======================================================================

============================================================
测试 1: 数据模型
============================================================
✅ Indicated Resources: 1 条
✅ Inferred Resources: 1 条
...

============================================================
测试 2: CriticMaster 反馈
============================================================
✅ 评分: 8.5/10
...

============================================================
测试 3: 配置管理
============================================================
✅ Extractor Model: gpt-4o
✅ Critic Model: qwen-max
✅ OpenAI API Key: 已配置 (sk-your-o...)
✅ DashScope API Key: 已配置 (sk-your-d...)

============================================================
测试 4: PDF 解析器
============================================================
⚠️  示例 PDF 不存在: data/samples/newmont_report.pdf
 请将 PDF 文件放入 data/samples/ 目录后重新测试

======================================================================
 测试结果汇总
======================================================================
✅ 通过 - 数据模型
✅ 通过 - Critic 反馈
✅ 通过 - 配置管理
❌ 失败 - PDF 解析器

总计: 3/4 测试通过

⚠️  有 1 个测试失败，请检查配置。
```

**✅ 成功标志**: 前 3 个测试全部通过  
**⚠️ PDF 解析器失败是正常的**，因为还没有放入实际的 PDF 文件

---

### 步骤 4: 准备 PDF 文件 (1 分钟)

将您的 NI 43-101 PDF 报告放入 `data/samples/` 目录：

```bash
# 创建 samples 目录（如果不存在）
mkdir -p data/samples

# 复制 PDF 文件到该目录
# 例如:
# data/samples/newmont_report.pdf
# data/samples/barrick_report.pdf
# data/samples/pilbara_report.pdf
```

** PDF 要求**:
- ✅ 必须是 NI 43-101 格式的技术报告
- ✅ 包含清晰的表格（Indicated/Inferred Resources）
- ✅ 文本可提取（非纯扫描版）
- ✅ 文件大小建议 < 50MB

---

### 步骤 5: 运行抽取 (1 分钟)

```bash
# 基本用法
python main.py --pdf-path data/samples/your_report.pdf \
               --output output/result.json

# 指定报告名称
python main.py --pdf-path data/samples/newmont_report.pdf \
               --output output/newmont.json \
               --report-name "Newmont Gold Report"
```

**预期输出**:
```
2026-06-13 10:30:15,123 - __main__ - INFO - ✅ 配置验证通过
2026-06-13 10:30:15,456 - __main__ - INFO - ======================================================================
2026-06-13 10:30:15,789 - __main__ - INFO -  处理报告: Newmont Gold Report
2026-06-13 10:30:16,012 - __main__ - INFO - 📁 PDF 路径: data/samples/newmont_report.pdf
2026-06-13 10:30:16,345 - __main__ - INFO -  输出路径: output/newmont.json
2026-06-13 10:30:16,678 - __main__ - INFO - ======================================================================
2026-06-13 10:30:17,901 - core.revise_loop - INFO - ============================================================
2026-06-13 10:30:18,234 - core.revise_loop - INFO - 第 1 轮迭代
2026-06-13 10:30:18,567 - core.revise_loop - INFO - ============================================================
2026-06-13 10:30:19,890 - agents.extractor_agent - INFO - 开始调用大模型进行资源抽取...
...
2026-06-13 10:30:45,123 - agents.critic_master - INFO - 评估完成: 评分 9.2/10, 发现 0 个问题
2026-06-13 10:30:45,456 - core.revise_loop - INFO - ✅ 评分 9.2 >= 8.0，通过！

======================================================================
 最终结果摘要
======================================================================
报告名称: Newmont Gold Report
状态: approved
迭代次数: 1
质量评分: 9.2/10
Indicated Resources: 2 条
  [1] 150.5 Mt @ 1.25 g/t Au = 6,050,000 oz
  [2] 85.3 Mt @ 0.95 g/t Au = 2,610,000 oz
Inferred Resources: 1 条
  [1] 80.2 Mt @ 0.95 g/t Au = 2,450,000 oz

✅ 结果已保存到: output/newmont.json

 抽取成功完成！
```

---

## 🎉 恭喜！您已成功运行系统

### 查看结果

```bash
# 查看 JSON 输出
cat output/result.json

# 或在 Windows 上
type output\result.json
```

**输出示例**:
```json
{
  "report_name": "Newmont Gold Report",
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
  "iteration_count": 1,
  "status": "approved",
  "critic_feedbacks": [],
  "abstain_reason": null
}
```

---

## ❓ 常见问题排查

### 问题 1: `ModuleNotFoundError: No module named 'xxx'`

**原因**: 依赖包未安装

**解决**:
```bash
pip install -r requirements.txt
```

---

### 问题 2: `缺少必要的 API Keys: OPENAI_API_KEY`

**原因**: `.env` 文件未配置或配置错误

**解决**:
1. 确认 `.env` 文件存在
2. 检查 API Key 是否正确填写
3. 确保没有多余的空格或引号

```bash
# 正确的格式
OPENAI_API_KEY=sk-your-key-here

# 错误的格式（不要加引号）
OPENAI_API_KEY="sk-your-key-here"  ❌
```

---

### 问题 3: `PDF 文件不存在: xxx`

**原因**: PDF 文件路径错误

**解决**:
```bash
# 检查文件是否存在
ls data/samples/your_report.pdf

# 使用绝对路径
python main.py --pdf-path /full/path/to/report.pdf
```

---

### 问题 4: API 调用超时或失败

**原因**: 网络连接问题或 API Key 无效

**解决**:
1. 检查网络连接
2. 验证 API Key 是否正确
3. 查看 `extraction.log` 中的详细错误信息

---

### 问题 5: 评分一直低于阈值

**原因**: PDF 质量不佳或表格不清晰

**解决**:
1. 检查 PDF 是否包含清晰的表格
2. 尝试降低 `MIN_SCORE_THRESHOLD`（如改为 7.0）
3. 手动检查 Ground Truth 进行对比

---

##  下一步

- 📖 阅读 [README.md](README.md) 了解项目概述
- 📖 阅读 [USAGE.md](USAGE.md) 学习高级用法
- 📖 阅读 [DELIVERY_CHECKLIST.md](DELIVERY_CHECKLIST.md) 查看完整交付清单
- 🧪 运行更多测试: `python test_system.py`
- 📊 对比 Ground Truth: 查看 `data/ground_truth/` 目录

---

## 🆘 获取帮助

如有问题，请：
1. 查看日志文件: `extraction.log`
2. 检查输出结果: `output/*.json`
3. 阅读文档: [USAGE.md](USAGE.md)
4. 查看常见问题: 上方"常见问题排查"部分

---

**祝您使用愉快！** 🎊
