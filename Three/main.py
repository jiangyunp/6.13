"""主入口 - NI 43-101 资源抽取系统"""

import argparse
import json
import logging
import os
from pathlib import Path

from config.settings import settings
from core.revise_loop import ReviseLoop
from core.models import FinalOutput, ExtractionStatus

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('extraction.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="NI 43-101 矿权报告资源自动抽取系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python main.py --pdf-path data/samples/newmont_report.pdf --output output/result.json
  python main.py --pdf-path data/samples/barrick_report.pdf --output output/barrick.json --report-name "Barrick Gold Report"
        """
    )
    
    parser.add_argument(
        "--pdf-path", 
        type=str, 
        required=True,
        help="PDF 文件路径"
    )
    
    parser.add_argument(
        "--output", 
        type=str, 
        default="output/result.json",
        help="输出 JSON 文件路径 (默认: output/result.json)"
    )
    
    parser.add_argument(
        "--report-name", 
        type=str, 
        default=None,
        help="报告名称 (默认: 从文件名提取)"
    )
    
    args = parser.parse_args()
    
    # 验证 PDF 文件是否存在
    if not os.path.exists(args.pdf_path):
        logger.error(f"PDF 文件不存在: {args.pdf_path}")
        return 1
    
    # 验证配置
    try:
        settings.validate()
        logger.info("✅ 配置验证通过")
    except ValueError as e:
        logger.error(f" 配置验证失败: {e}")
        logger.info("请创建 .env 文件并配置必要的 API Keys")
        return 1
    
    # 确定报告名称
    report_name = args.report_name or Path(args.pdf_path).stem
    
    # 创建输出目录
    output_dir = os.path.dirname(args.output)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
        logger.info(f"创建输出目录: {output_dir}")
    
    try:
        # 运行抽取流程
        logger.info("=" * 70)
        logger.info(f" 处理报告: {report_name}")
        logger.info(f"📁 PDF 路径: {args.pdf_path}")
        logger.info(f"💾 输出路径: {args.output}")
        logger.info("=" * 70)
        
        revise_loop = ReviseLoop()
        result: FinalOutput = revise_loop.run(
            pdf_path=args.pdf_path,
            report_name=report_name
        )
        
        # 输出结果
        logger.info("\n" + "=" * 70)
        logger.info("📊 最终结果摘要")
        logger.info("=" * 70)
        logger.info(f"报告名称: {result.report_name}")
        logger.info(f"状态: {result.status.value}")
        logger.info(f"迭代次数: {result.iteration_count}")
        logger.info(f"质量评分: {result.quality_score}/10")
        
        if result.extraction_results.indicated_resources:
            logger.info(f"Indicated Resources: {len(result.extraction_results.indicated_resources)} 条")
            for i, res in enumerate(result.extraction_results.indicated_resources, 1):
                logger.info(f"  [{i}] {res.ore_tonnage_mt} Mt @ {res.grade_value} {res.grade_unit} "
                          f"= {res.metal_content} {res.metal_unit}")
        
        if result.extraction_results.inferred_resources:
            logger.info(f"Inferred Resources: {len(result.extraction_results.inferred_resources)} 条")
            for i, res in enumerate(result.extraction_results.inferred_resources, 1):
                logger.info(f"  [{i}] {res.ore_tonnage_mt} Mt @ {res.grade_value} {res.grade_unit} "
                          f"= {res.metal_content} {res.metal_unit}")
        
        if result.status == ExtractionStatus.ABSTAIN:
            logger.warning(f"\n️  弃权原因: {result.abstain_reason}")
        
        # 保存结果到文件
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(result.model_dump(), f, indent=2, ensure_ascii=False)
        
        logger.info(f"\n✅ 结果已保存到: {args.output}")
        
        # 根据状态返回不同的退出码
        if result.status == ExtractionStatus.APPROVED:
            logger.info("\n 抽取成功完成！")
            return 0
        else:
            logger.warning("\n⚠️  抽取未能达到质量要求，需要人工审核")
            return 2
        
    except Exception as e:
        logger.error(f"\n❌ 处理过程中发生错误: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    exit(main())
