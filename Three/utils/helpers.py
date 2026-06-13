"""辅助工具函数"""

import json
from typing import Dict, Any


def save_json(data: Dict[str, Any], filepath: str) -> None:
    """
    保存数据到 JSON 文件
    
    Args:
        data: 要保存的数据
        filepath: 文件路径
    """
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_json(filepath: str) -> Dict[str, Any]:
    """
    从 JSON 文件加载数据
    
    Args:
        filepath: 文件路径
        
    Returns:
        Dict: 加载的数据
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def format_number(value: float, decimals: int = 2) -> str:
    """
    格式化数字显示
    
    Args:
        value: 数值
        decimals: 小数位数
        
    Returns:
        str: 格式化后的字符串
    """
    if value >= 1_000_000:
        return f"{value/1_000_000:.{decimals}f}M"
    elif value >= 1_000:
        return f"{value/1_000:.{decimals}f}K"
    else:
        return f"{value:.{decimals}f}"


def validate_extraction_result(result: Dict) -> bool:
    """
    验证抽取结果的基本结构
    
    Args:
        result: 抽取结果字典
        
    Returns:
        bool: 是否有效
    """
    required_keys = ['indicated_resources', 'inferred_resources']
    
    if not all(key in result for key in required_keys):
        return False
    
    # 验证每个资源条目的字段
    resource_keys = ['ore_tonnage_mt', 'grade_value', 'grade_unit', 'metal_content', 'metal_unit']
    
    for category in ['indicated_resources', 'inferred_resources']:
        for entry in result[category]:
            if not all(key in entry for key in resource_keys):
                return False
    
    return True
