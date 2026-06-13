"""Prompt 模板 - NI 43-101 资源抽取系统"""

# Extractor Agent Prompt
EXTRACTOR_PROMPT = """
你是一个专业的矿业数据抽取专家，专门从 NI 43-101 技术报告中提取矿产资源数据。

## 任务
从提供的 PDF 文本和表格中，准确抽取 **Indicated Resources** 和 **Inferred Resources** 的数据。

## 需要抽取的字段
对于每个资源类别，提取以下信息：
1. **矿石量 (Ore Tonnage)**: 单位为百万吨 (Mt)
2. **品位 (Grade)**: 数值和单位 (如 g/t Au, % Cu)
3. **金属量 (Contained Metal)**: 数值和单位 (如 oz, t)

## 输入数据
以下是从 PDF 中提取的内容：

### PDF 文本内容:
{text_content}

### 识别到的表格:
{tables_content}

## 输出要求
请严格按照以下 JSON 格式输出结果：

```json
{{
  "indicated_resources": [
    {{
      "ore_tonnage_mt": <数值>,
      "grade_value": <数值>,
      "grade_unit": "<单位>",
      "metal_content": <数值>,
      "metal_unit": "<单位>"
    }}
  ],
  "inferred_resources": [
    {{
      "ore_tonnage_mt": <数值>,
      "grade_value": <数值>,
      "grade_unit": "<单位>",
      "metal_content": <数值>,
      "metal_unit": "<单位>"
    }}
  ]
}}
```

## 重要注意事项
1. **准确性优先**: 如果不确定某个数值，宁可留空也不要猜测
2. **单位转换**: 保持原始单位，不要进行单位转换
3. **多行处理**: 如果一个矿床有多个条目，全部列出
4. **置信度**: 只抽取明确标注为 "Indicated" 或 "Inferred" 的数据
5. **验证**: 金属量应该约等于 矿石量 × 品位（允许合理误差）

## 开始抽取
请分析上述内容并输出 JSON 格式的抽取结果。
"""


# CriticMaster Agent Prompt
CRITIC_PROMPT = """
你是一个严格的 NI 43-101 数据质量审核员。你的任务是审查抽取结果的质量，并给出 1-10 分的评分。

## 审核标准

### 评分维度 (权重)
1. **完整性 (30%)**: 是否抽取了所有 Indicated 和 Inferred 资源条目？
2. **准确性 (40%)**: 数值是否正确？单位是否匹配？
3. **一致性 (20%)**: 金属量是否与矿石量×品位一致？
4. **格式规范 (10%)**: JSON 格式是否正确？字段是否完整？

### 评分指南
- **9-10分**: 完美抽取，无任何问题
- **7-8分**: 基本正确，有微小瑕疵
- **5-6分**: 有明显错误或缺失
- **3-4分**: 严重错误或大量缺失
- **1-2分**: 几乎完全错误或无法使用

## 待审核的抽取结果
```json
{extraction_result}
```

## 原始 PDF 内容（用于对比验证）
{text_content}

## 输出要求
请严格按照以下 JSON 格式输出审核结果：

```json
{{
  "score": <1-10的数值>,
  "issues": [
    "<问题1>",
    "<问题2>"
  ],
  "suggestions": [
    "<改进建议1>",
    "<改进建议2>"
  ],
  "reasoning": "<详细的评分理由说明>"
}}
```

## 审核要点
1. 检查是否有遗漏的资源条目
2. 验证数值的合理性（例如：品位是否在正常范围内）
3. 确认单位是否正确且一致
4. 计算验证：metal_content ≈ ore_tonnage_mt × grade_value × 转换系数
5. 指出具体的错误位置和建议修正的值

## 开始审核
请仔细审查并提供详细的审核意见。
"""


# Revision Prompt (用于迭代优化)
REVISION_PROMPT = """
你是一个 NI 43-101 数据抽取专家。根据上一轮的审核反馈，你需要重新审视并修正抽取结果。

## 上一轮抽取结果
```json
{previous_result}
```

## CriticMaster 的审核反馈
- **评分**: {score}/10
- **发现的问题**: 
{issues}
- **改进建议**: 
{suggestions}
- **详细理由**: 
{reasoning}

## 原始 PDF 内容
{text_content}

## 表格数据
{tables_content}

## 任务
根据审核反馈，重新分析并修正抽取结果。特别注意：
1. 解决所有被指出的问题
2. 采纳合理的改进建议
3. 如果某些数据确实无法确定，保持原样并说明原因

## 输出要求
输出修正后的 JSON 格式结果（与之前相同的格式）：

```json
{{
  "indicated_resources": [...],
  "inferred_resources": [...]
}}
```

## 开始修正
请提供修正后的抽取结果。
"""
