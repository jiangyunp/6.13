"""Extractor Agent - 资源抽取模块

支持多种大模型：GPT-4o, Claude, DeepSeek
"""

import json
import logging
from typing import Dict, Optional
from openai import OpenAI
import anthropic
import requests

from config.settings import settings
from config.prompts import EXTRACTOR_PROMPT
from core.models import ExtractionResult

logger = logging.getLogger(__name__)


class ExtractorAgent:
    """资源抽取 Agent"""
    
    def __init__(self):
        """初始化 Extractor Agent"""
        self.config = settings.get_extractor_config()
        self.model_type = self._detect_model_type()
        logger.info(f"Extractor Agent 初始化，使用模型: {settings.EXTRACTOR_MODEL}")
    
    def _detect_model_type(self) -> str:
        """检测使用的模型类型"""
        if settings.EXTRACTOR_MODEL.startswith("gpt"):
            return "openai"
        elif settings.EXTRACTOR_MODEL.startswith("claude"):
            return "anthropic"
        elif settings.EXTRACTOR_MODEL.startswith("deepseek"):
            return "deepseek"
        else:
            raise ValueError(f"不支持的模型: {settings.EXTRACTOR_MODEL}")
    
    def extract(self, text_content: str, tables_content: str) -> ExtractionResult:
        """
        从 PDF 内容中抽取资源数据
        
        Args:
            text_content: PDF 文本内容
            tables_content: 表格内容（Markdown 格式）
            
        Returns:
            ExtractionResult: 抽取结果
        """
        # 构建 Prompt
        prompt = EXTRACTOR_PROMPT.format(
            text_content=text_content[:10000],  # 限制长度避免超出 token 限制
            tables_content=tables_content
        )
        
        logger.info("开始调用大模型进行资源抽取...")
        
        try:
            # 根据模型类型调用不同的 API
            if self.model_type == "openai":
                response = self._call_openai(prompt)
            elif self.model_type == "anthropic":
                response = self._call_anthropic(prompt)
            elif self.model_type == "deepseek":
                response = self._call_deepseek(prompt)
            else:
                raise ValueError(f"未知的模型类型: {self.model_type}")
            
            # 解析 JSON 响应
            extraction_data = self._parse_json_response(response)
            
            # 转换为 Pydantic 模型
            result = ExtractionResult(**extraction_data)
            
            logger.info(f"抽取完成: {len(result.indicated_resources)} Indicated, "
                       f"{len(result.inferred_resources)} Inferred")
            
            return result
            
        except Exception as e:
            logger.error(f"抽取失败: {e}")
            raise
    
    def _call_openai(self, prompt: str) -> str:
        """调用 OpenAI API (GPT-4o)"""
        client = OpenAI(api_key=self.config["api_key"])
        
        response = client.chat.completions.create(
            model=self.config["model_name"],
            messages=[
                {"role": "system", "content": "你是一个专业的矿业数据抽取专家。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,  # 低温度以保证准确性
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    
    def _call_anthropic(self, prompt: str) -> str:
        """调用 Anthropic API (Claude)"""
        client = anthropic.Anthropic(api_key=self.config["api_key"])
        
        message = client.messages.create(
            model=self.config["model_name"],
            max_tokens=2000,
            temperature=0.1,
            system="你是一个专业的矿业数据抽取专家。",
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        return message.content[0].text
    
    def _call_deepseek(self, prompt: str) -> str:
        """调用 DeepSeek API"""
        url = f"{self.config['base_url']}/chat/completions"
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config['api_key']}"
        }
        
        payload = {
            "model": self.config["model_name"],
            "messages": [
                {"role": "system", "content": "你是一个专业的矿业数据抽取专家。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.1,
            "max_tokens": 2000
        }
        
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        
        data = response.json()
        return data["choices"][0]["message"]["content"]
    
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
