"""CriticMaster Agent - 评分审核模块

使用 Qwen/GLM 等模型对抽取结果进行质量评估
"""

import json
import logging
from typing import Dict
import requests

from config.settings import settings
from config.prompts import CRITIC_PROMPT
from core.models import ExtractionResult, CriticFeedback

logger = logging.getLogger(__name__)


class CriticMasterAgent:
    """CriticMaster 审核 Agent"""
    
    def __init__(self):
        """初始化 CriticMaster Agent"""
        self.config = settings.get_critic_config()
        logger.info(f"CriticMaster Agent 初始化，使用模型: {settings.CRITIC_MODEL}")
    
    def evaluate(self, 
                 extraction_result: ExtractionResult, 
                 text_content: str) -> CriticFeedback:
        """
        对抽取结果进行质量评估
        
        Args:
            extraction_result: 抽取结果
            text_content: 原始 PDF 文本内容
            
        Returns:
            CriticFeedback: 评分和反馈
        """
        # 将抽取结果转换为 JSON 字符串
        result_json = extraction_result.model_dump_json(indent=2)
        
        # 构建 Prompt
        prompt = CRITIC_PROMPT.format(
            extraction_result=result_json,
            text_content=text_content[:10000]  # 限制长度
        )
        
        logger.info("开始调用 CriticMaster 进行质量评估...")
        
        try:
            # 调用 Qwen/GLM API
            response_text = self._call_qwen(prompt)
            
            # 解析 JSON 响应
            feedback_data = self._parse_json_response(response_text)
            
            # 转换为 Pydantic 模型
            feedback = CriticFeedback(**feedback_data)
            
            logger.info(f"评估完成: 评分 {feedback.score}/10, "
                       f"发现 {len(feedback.issues)} 个问题")
            
            return feedback
            
        except Exception as e:
            logger.error(f"评估失败: {e}")
            raise
    
    def _call_qwen(self, prompt: str) -> str:
        """
        调用阿里云 DashScope API (Qwen/GLM)
        
        Args:
            prompt: 提示词
            
        Returns:
            str: 模型响应文本
        """
        url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config['api_key']}"
        }
        
        payload = {
            "model": self.config["model_name"],
            "input": {
                "messages": [
                    {"role": "system", "content": "你是一个严格的 NI 43-101 数据质量审核员。"},
                    {"role": "user", "content": prompt}
                ]
            },
            "parameters": {
                "temperature": 0.1,
                "max_tokens": 2000
            }
        }
        
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        
        data = response.json()
        
        # DashScope 返回格式
        if "output" in data and "text" in data["output"]:
            return data["output"]["text"]
        else:
            raise ValueError(f"DashScope API 返回异常: {data}")
    
    def _parse_json_response(self, response_text: str) -> Dict:
        """
        从模型响应中解析 JSON
        
        Args:
            response_text: 模型返回的文本
            
        Returns:
            Dict: 解析后的 JSON 数据
        """
        # 尝试直接解析
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass
        
        # 尝试提取代码块中的 JSON
        import re
        json_pattern = r'```json\s*(.*?)\s*```'
        match = re.search(json_pattern, response_text, re.DOTALL)
        
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        
        # 尝试找到第一个 { 和最后一个 }
        start = response_text.find('{')
        end = response_text.rfind('}')
        
        if start != -1 and end != -1:
            try:
                return json.loads(response_text[start:end+1])
            except json.JSONDecodeError:
                pass
        
        raise ValueError(f"无法从响应中解析 JSON:\n{response_text}")
    
    @staticmethod
    def validate_score(feedback: CriticFeedback) -> bool:
        """
        验证评分是否有效
        
        Args:
            feedback: 评分反馈
            
        Returns:
            bool: 评分是否有效
        """
        if not (1.0 <= feedback.score <= 10.0):
            logger.warning(f"无效评分: {feedback.score}")
            return False
        
        if not feedback.reasoning or len(feedback.reasoning.strip()) < 10:
            logger.warning("评分理由不充分")
            return False
        
        return True
