"""
NI 43-101 资源抽取系统 - 快速测试脚本

此脚本用于验证系统配置是否正确，无需实际 PDF 文件即可测试。
"""

import json
import logging
from core.models import ExtractionResult, ResourceEntry, CriticFeedback

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_models():
    """测试数据模型"""
    logger.info("=" * 60)
    logger.info("测试 1: 数据模型")
    logger.info("=" * 60)
    
    # 创建示例抽取结果
    result = ExtractionResult(
        indicated_resources=[
            ResourceEntry(
                ore_tonnage_mt=150.5,
                grade_value=1.25,
                grade_unit="g/t Au",
                metal_content=6050000,
                metal_unit="oz"
            )
        ],
        inferred_resources=[
            ResourceEntry(
                ore_tonnage_mt=80.2,
                grade_value=0.95,
                grade_unit="g/t Au",
                metal_content=2450000,
                metal_unit="oz"
            )
        ]
    )
    
    logger.info(f"✅ Indicated Resources: {len(result.indicated_resources)} 条")
    logger.info(f"✅ Inferred Resources: {len(result.inferred_resources)} 条")
    logger.info(f"✅ 总金属量 (Indicated): {result.total_indicated_metal():,.0f} oz")
    logger.info(f"✅ 总金属量 (Inferred): {result.total_inferred_metal():,.0f} oz")
    
    # 转换为 JSON
    result_json = result.model_dump()
    logger.info(f"\nJSON 输出:\n{json.dumps(result_json, indent=2, ensure_ascii=False)}")
    
    return True


def test_critic_feedback():
    """测试 Critic 反馈模型"""
    logger.info("\n" + "=" * 60)
    logger.info("测试 2: CriticMaster 反馈")
    logger.info("=" * 60)
    
    feedback = CriticFeedback(
        score=8.5,
        issues=["缺少第 2 个条目", "单位不一致"],
        suggestions=["检查 Page 15", "统一使用 g/t Au"],
        reasoning="整体质量良好，但存在少量遗漏"
    )
    
    logger.info(f"✅ 评分: {feedback.score}/10")
    logger.info(f"✅ 问题数: {len(feedback.issues)}")
    logger.info(f"✅ 建议数: {len(feedback.suggestions)}")
    logger.info(f"✅ 理由长度: {len(feedback.reasoning)} 字符")
    
    return True


def test_config():
    """测试配置加载"""
    logger.info("\n" + "=" * 60)
    logger.info("测试 3: 配置管理")
    logger.info("=" * 60)
    
    try:
        from config.settings import settings
        
        logger.info(f"✅ Extractor Model: {settings.EXTRACTOR_MODEL}")
        logger.info(f"✅ Critic Model: {settings.CRITIC_MODEL}")
        logger.info(f"✅ Max Iterations: {settings.MAX_ITERATIONS}")
        logger.info(f"✅ Min Score Threshold: {settings.MIN_SCORE_THRESHOLD}")
        
        # 检查 API Keys（不显示完整内容）
        if settings.OPENAI_API_KEY:
            logger.info(f"✅ OpenAI API Key: 已配置 ({settings.OPENAI_API_KEY[:8]}...)")
        else:
            logger.warning("⚠️  OpenAI API Key: 未配置")
        
        if settings.DASHSCOPE_API_KEY:
            logger.info(f"✅ DashScope API Key: 已配置 ({settings.DASHSCOPE_API_KEY[:8]}...)")
        else:
            logger.warning("️  DashScope API Key: 未配置")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 配置加载失败: {e}")
        return False


def test_pdf_parser():
    """测试 PDF 解析器（需要实际 PDF 文件）"""
    logger.info("\n" + "=" * 60)
    logger.info("测试 4: PDF 解析器")
    logger.info("=" * 60)
    
    try:
        from core.pdf_parser import PDFParser
        import os
        
        # 检查是否有示例 PDF
        sample_pdf = "data/samples/newmont_report.pdf"
        
        if os.path.exists(sample_pdf):
            logger.info(f" 找到示例 PDF: {sample_pdf}")
            
            parser = PDFParser(sample_pdf)
            content = parser.get_full_content()
            
            logger.info(f"✅ 总页数: {content['total_pages']}")
            logger.info(f"✅ 表格数: {content['total_tables']}")
            logger.info(f"✅ 文本长度: {len(content['text'])} 字符")
            
            return True
        else:
            logger.warning(f"⚠️  示例 PDF 不存在: {sample_pdf}")
            logger.info(" 请将 PDF 文件放入 data/samples/ 目录后重新测试")
            return False
            
    except Exception as e:
        logger.error(f"❌ PDF 解析测试失败: {e}")
        return False


def main():
    """运行所有测试"""
    logger.info("\n" + "=" * 70)
    logger.info(" NI 43-101 资源抽取系统 - 快速测试")
    logger.info("=" * 70 + "\n")
    
    results = []
    
    # 运行测试
    results.append(("数据模型", test_models()))
    results.append(("Critic 反馈", test_critic_feedback()))
    results.append(("配置管理", test_config()))
    results.append(("PDF 解析器", test_pdf_parser()))
    
    # 汇总结果
    logger.info("\n" + "=" * 70)
    logger.info(" 测试结果汇总")
    logger.info("=" * 70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        logger.info(f"{status} - {name}")
    
    logger.info(f"\n总计: {passed}/{total} 测试通过")
    
    if passed == total:
        logger.info("\n 所有测试通过！系统配置正确。")
        logger.info("\n下一步:")
        logger.info("1. 将 PDF 文件放入 data/samples/ 目录")
        logger.info("2. 运行: python main.py --pdf-path data/samples/your_report.pdf")
        return 0
    else:
        logger.warning(f"\n⚠️  有 {total - passed} 个测试失败，请检查配置。")
        return 1


if __name__ == "__main__":
    exit(main())
