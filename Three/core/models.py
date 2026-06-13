"""数据模型定义 - NI 43-101 资源抽取结果"""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


class ResourceCategory(str, Enum):
    """资源类别枚举"""
    INDICATED = "indicated"
    INFERRED = "inferred"


class ResourceEntry(BaseModel):
    """单个资源条目"""
    ore_tonnage_mt: float = Field(
        ..., 
        description="矿石量 (百万吨 Mt)",
        ge=0
    )
    grade_value: float = Field(
        ..., 
        description="品位数值",
        ge=0
    )
    grade_unit: str = Field(
        ..., 
        description="品位单位 (g/t Au, % Cu, etc.)"
    )
    metal_content: float = Field(
        ..., 
        description="金属量",
        ge=0
    )
    metal_unit: str = Field(
        ..., 
        description="金属量单位 (oz, t)"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "ore_tonnage_mt": 150.5,
                "grade_value": 1.25,
                "grade_unit": "g/t Au",
                "metal_content": 6050000,
                "metal_unit": "oz"
            }
        }


class ExtractionResult(BaseModel):
    """抽取结果"""
    indicated_resources: List[ResourceEntry] = Field(
        default_factory=list,
        description="Indicated Resources 列表"
    )
    inferred_resources: List[ResourceEntry] = Field(
        default_factory=list,
        description="Inferred Resources 列表"
    )
    
    def total_indicated_metal(self) -> float:
        """计算 Indicated 总金属量"""
        return sum(r.metal_content for r in self.indicated_resources)
    
    def total_inferred_metal(self) -> float:
        """计算 Inferred 总金属量"""
        return sum(r.metal_content for r in self.inferred_resources)


class CriticFeedback(BaseModel):
    """CriticMaster 评分反馈"""
    score: float = Field(
        ..., 
        description="质量评分 (1-10)",
        ge=1.0, 
        le=10.0
    )
    issues: List[str] = Field(
        default_factory=list,
        description="发现的问题列表"
    )
    suggestions: List[str] = Field(
        default_factory=list,
        description="改进建议列表"
    )
    reasoning: str = Field(
        ..., 
        description="评分理由说明"
    )


class ExtractionStatus(str, Enum):
    """抽取状态"""
    APPROVED = "approved"           # 通过
    NEEDS_REVISION = "needs_revision"  # 需要修订
    ABSTAIN = "abstain"             # 弃权/待人工审核


class FinalOutput(BaseModel):
    """最终输出结果"""
    report_name: str = Field(
        ..., 
        description="报告名称"
    )
    extraction_results: ExtractionResult = Field(
        ..., 
        description="抽取的资源数据"
    )
    quality_score: Optional[float] = Field(
        None, 
        description="最终质量评分"
    )
    iteration_count: int = Field(
        ..., 
        description="迭代次数",
        ge=1, 
        le=3
    )
    status: ExtractionStatus = Field(
        ..., 
        description="最终状态"
    )
    critic_feedbacks: List[CriticFeedback] = Field(
        default_factory=list,
        description="各轮次的 Critic 反馈"
    )
    abstain_reason: Optional[str] = Field(
        None,
        description="弃权原因（如果状态为 abstain）"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "report_name": "Newmont NI 43-101 Report",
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
                "iteration_count": 2,
                "status": "approved",
                "critic_feedbacks": [],
                "abstain_reason": None
            }
        }
