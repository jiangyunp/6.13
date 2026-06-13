"""Revise Loop - 迭代审核循环

实现最多 3 轮的抽取-审核-修正循环
评分 ≥ 8 分通过，否则进入 "abstain + 标注待人工审核"
"""

import logging
from typing import Tuple, Optional

from config.settings import settings
from config.prompts import REVISION_PROMPT
from core.models import (
    ExtractionResult, 
    CriticFeedback, 
    FinalOutput,
    ExtractionStatus
)
from core.pdf_parser import PDFParser
from agents.extractor_agent import ExtractorAgent
from agents.critic_master import CriticMasterAgent

logger = logging.getLogger(__name__)


class ReviseLoop:
    """迭代审核循环控制器"""
    
    def __init__(self):
        """初始化 Revise Loop"""
        self.extractor = ExtractorAgent()
        self.critic = CriticMasterAgent()
        self.max_iterations = settings.MAX_ITERATIONS
        self.min_score = settings.MIN_SCORE_THRESHOLD
        
        logger.info(f"Revise Loop 初始化: max_iterations={self.max_iterations}, "
                   f"min_score={self.min_score}")
    
    def run(self, pdf_path: str, report_name: str) -> FinalOutput:
        """
        运行完整的抽取-审核-修正流程
        
        Args:
            pdf_path: PDF 文件路径
            report_name: 报告名称
            
        Returns:
            FinalOutput: 最终输出结果
        """
        logger.info(f"开始处理报告: {report_name}")
        
        # 1. 解析 PDF
        parser = PDFParser(pdf_path)
        pdf_content = parser.get_full_content()
        text_content = pdf_content["text"]
        tables = pdf_content["tables"]
        
        # 将表格转换为 Markdown 格式
        tables_content = self._format_tables(tables)
        
        # 2. 初始化变量
        current_result: Optional[ExtractionResult] = None
        feedbacks = []
        iteration = 0
        
        # 3. 迭代循环
        for iteration in range(1, self.max_iterations + 1):
            logger.info(f"\n{'='*60}")
            logger.info(f"第 {iteration} 轮迭代")
            logger.info(f"{'='*60}")
            
            try:
                # 3.1 抽取阶段
                if iteration == 1:
                    # 第一轮：直接抽取
                    logger.info("执行初始抽取...")
                    current_result = self.extractor.extract(text_content, tables_content)
                else:
                    # 后续轮次：根据反馈修正
                    logger.info("根据反馈进行修正抽取...")
                    current_result = self._revise_extraction(
                        previous_result=current_result,
                        feedback=feedbacks[-1],
                        text_content=text_content,
                        tables_content=tables_content
                    )
                
                # 3.2 审核阶段
                logger.info("执行质量评估...")
                feedback = self.critic.evaluate(current_result, text_content)
                feedbacks.append(feedback)
                
                logger.info(f"第 {iteration} 轮评分: {feedback.score}/10")
                
                # 3.3 判断是否通过
                if feedback.score >= self.min_score:
                    logger.info(f"✅ 评分 {feedback.score} >= {self.min_score}，通过！")
                    
                    return FinalOutput(
                        report_name=report_name,
                        extraction_results=current_result,
                        quality_score=feedback.score,
                        iteration_count=iteration,
                        status=ExtractionStatus.APPROVED,
                        critic_feedbacks=feedbacks
                    )
                else:
                    logger.warning(f"⚠️ 评分 {feedback.score} < {self.min_score}，需要继续优化")
                    
                    # 如果已经是最后一轮，进入 abstain 状态
                    if iteration == self.max_iterations:
                        logger.error(f"❌ 已达到最大迭代次数 {self.max_iterations}，进入 abstain 状态")
                        
                        return FinalOutput(
                            report_name=report_name,
                            extraction_results=current_result,
                            quality_score=feedback.score,
                            iteration_count=iteration,
                            status=ExtractionStatus.ABSTAIN,
                            critic_feedbacks=feedbacks,
                            abstain_reason=f"经过 {self.max_iterations} 轮迭代后，"
                                         f"最高评分仅为 {feedback.score}，未达到阈值 {self.min_score}。"
                                         f"最后发现的问题: {'; '.join(feedback.issues[:3])}"
                        )
                    
            except Exception as e:
                logger.error(f"第 {iteration} 轮迭代失败: {e}")
                
                # 如果是第一轮就失败，直接返回 abstain
                if iteration == 1:
                    return FinalOutput(
                        report_name=report_name,
                        extraction_results=ExtractionResult(),
                        quality_score=0.0,
                        iteration_count=iteration,
                        status=ExtractionStatus.ABSTAIN,
                        critic_feedbacks=[],
                        abstain_reason=f"初始抽取失败: {str(e)}"
                    )
                
                # 如果是后续轮次失败，使用上一轮的结果
                logger.warning("使用上一轮的结果作为最终输出")
                break
        
        # 4. 如果循环正常结束但未通过，返回 abstain
        return FinalOutput(
            report_name=report_name,
            extraction_results=current_result,
            quality_score=feedbacks[-1].score if feedbacks else 0.0,
            iteration_count=iteration,
            status=ExtractionStatus.ABSTAIN,
            critic_feedbacks=feedbacks,
            abstain_reason="未能在规定时间内达到质量要求"
        )
    
    def _format_tables(self, tables: list) -> str:
        """
        将表格列表格式化为字符串
        
        Args:
            tables: 表格列表
            
        Returns:
            str: 格式化后的表格内容
        """
        if not tables:
            return "无表格数据"
        
        formatted = []
        for i, table in enumerate(tables, 1):
            formatted.append(f"\n### 表格 {i} (Page {table['page']})")
            markdown = PDFParser.table_to_markdown(table['data'])
            formatted.append(markdown)
        
        return "\n".join(formatted)
    
    def _revise_extraction(self, 
                          previous_result: ExtractionResult,
                          feedback: CriticFeedback,
                          text_content: str,
                          tables_content: str) -> ExtractionResult:
        """
        根据反馈修正抽取结果
        
        Args:
            previous_result: 上一轮的抽取结果
            feedback: Critic 的反馈
            text_content: PDF 文本内容
            tables_content: 表格内容
            
        Returns:
            ExtractionResult: 修正后的抽取结果
        """
        # 构建 Revision Prompt
        prompt = REVISION_PROMPT.format(
            previous_result=previous_result.model_dump_json(indent=2),
            score=feedback.score,
            issues="\n".join(f"- {issue}" for issue in feedback.issues),
            suggestions="\n".join(f"- {suggestion}" for suggestion in feedback.suggestions),
            reasoning=feedback.reasoning,
            text_content=text_content[:10000],
            tables_content=tables_content
        )
        
        logger.info("调用 Extractor 进行修正...")
        
        # 复用 Extractor 的 JSON 解析逻辑
        import json
        import re
        from openai import OpenAI
        import anthropic
        import requests
        from config.settings import settings
        
        config = settings.get_extractor_config()
        model_type = "openai" if settings.EXTRACTOR_MODEL.startswith("gpt") else \
                    "anthropic" if settings.EXTRACTOR_MODEL.startswith("claude") else "deepseek"
        
        # 调用模型
        if model_type == "openai":
            client = OpenAI(api_key=config["api_key"])
            response = client.chat.completions.create(
                model=config["model_name"],
                messages=[
                    {"role": "system", "content": "你是一个专业的矿业数据抽取专家。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=2000
            )
            response_text = response.choices[0].message.content
        
        elif model_type == "anthropic":
            client = anthropic.Anthropic(api_key=config["api_key"])
            message = client.messages.create(
                model=config["model_name"],
                max_tokens=2000,
                temperature=0.1,
                system="你是一个专业的矿业数据抽取专家。",
                messages=[{"role": "user", "content": prompt}]
            )
            response_text = message.content[0].text
        
        else:  # deepseek
            url = f"{config['base_url']}/chat/completions"
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {config['api_key']}"
            }
            payload = {
                "model": config["model_name"],
                "messages": [
                    {"role": "system", "content": "你是一个专业的矿业数据抽取专家。"},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1,
                "max_tokens": 2000
            }
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            response_text = response.json()["choices"][0]["message"]["content"]
        
        # 解析 JSON
        try:
            extraction_data = json.loads(response_text)
        except json.JSONDecodeError:
            # 尝试提取代码块
            json_pattern = r'```json\s*(.*?)\s*```'
            match = re.search(json_pattern, response_text, re.DOTALL)
            if match:
                extraction_data = json.loads(match.group(1))
            else:
                # 尝试找到 { }
                start = response_text.find('{')
                end = response_text.rfind('}')
                if start != -1 and end != -1:
                    extraction_data = json.loads(response_text[start:end+1])
                else:
                    raise ValueError(f"无法解析修正后的 JSON: {response_text}")
        
        return ExtractionResult(**extraction_data)
