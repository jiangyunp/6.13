"""配置管理模块"""

import os
from dotenv import load_dotenv
from typing import Optional

# 加载环境变量
load_dotenv()


class Settings:
    """应用配置"""
    
    # API Keys
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
    
    # Model Configuration
    EXTRACTOR_MODEL: str = os.getenv("EXTRACTOR_MODEL", "gpt-4o")
    CRITIC_MODEL: str = os.getenv("CRITIC_MODEL", "qwen-max")
    
    # Extraction Settings
    MAX_ITERATIONS: int = int(os.getenv("MAX_ITERATIONS", "3"))
    MIN_SCORE_THRESHOLD: float = float(os.getenv("MIN_SCORE_THRESHOLD", "8.0"))
    
    @classmethod
    def validate(cls) -> bool:
        """验证必要的配置是否存在"""
        required_keys = []
        
        # 根据选择的模型检查对应的 API Key
        if cls.EXTRACTOR_MODEL.startswith("gpt"):
            required_keys.append(("OPENAI_API_KEY", cls.OPENAI_API_KEY))
        elif cls.EXTRACTOR_MODEL.startswith("claude"):
            required_keys.append(("ANTHROPIC_API_KEY", cls.ANTHROPIC_API_KEY))
        elif cls.EXTRACTOR_MODEL.startswith("deepseek"):
            required_keys.append(("DEEPSEEK_API_KEY", cls.DEEPSEEK_API_KEY))
        
        if cls.CRITIC_MODEL.startswith("qwen") or cls.CRITIC_MODEL.startswith("glm"):
            required_keys.append(("DASHSCOPE_API_KEY", cls.DASHSCOPE_API_KEY))
        
        missing = [name for name, value in required_keys if not value]
        
        if missing:
            raise ValueError(f"缺少必要的 API Keys: {', '.join(missing)}")
        
        return True
    
    @classmethod
    def get_extractor_config(cls) -> dict:
        """获取 Extractor Agent 的配置"""
        configs = {
            "gpt-4o": {
                "api_key": cls.OPENAI_API_KEY,
                "base_url": "https://api.openai.com/v1",
                "model_name": "gpt-4o"
            },
            "claude-3-opus": {
                "api_key": cls.ANTHROPIC_API_KEY,
                "model_name": "claude-3-opus-20240229"
            },
            "deepseek-chat": {
                "api_key": cls.DEEPSEEK_API_KEY,
                "base_url": "https://api.deepseek.com/v1",
                "model_name": "deepseek-chat"
            }
        }
        
        return configs.get(cls.EXTRACTOR_MODEL, configs["gpt-4o"])
    
    @classmethod
    def get_critic_config(cls) -> dict:
        """获取 CriticMaster Agent 的配置"""
        configs = {
            "qwen-max": {
                "api_key": cls.DASHSCOPE_API_KEY,
                "model_name": "qwen-max"
            },
            "glm-4": {
                "api_key": cls.DASHSCOPE_API_KEY,
                "model_name": "glm-4"
            }
        }
        
        return configs.get(cls.CRITIC_MODEL, configs["qwen-max"])


# 全局配置实例
settings = Settings()
