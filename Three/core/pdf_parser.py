"""PDF 解析工具 - 从 NI 43-101 PDF 中提取文本和表格"""

import pdfplumber
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class PDFParser:
    """PDF 解析器"""
    
    def __init__(self, pdf_path: str):
        """
        初始化 PDF 解析器
        
        Args:
            pdf_path: PDF 文件路径
        """
        self.pdf_path = pdf_path
        self.text_content = ""
        self.tables = []
        
    def extract_text(self) -> str:
        """
        提取 PDF 全部文本内容
        
        Returns:
            str: 完整的文本内容
        """
        try:
            with pdfplumber.open(self.pdf_path) as pdf:
                text_pages = []
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_pages.append(text)
                
                self.text_content = "\n\n".join(text_pages)
                logger.info(f"成功提取 {len(text_pages)} 页文本")
                return self.text_content
                
        except Exception as e:
            logger.error(f"提取 PDF 文本失败: {e}")
            raise
    
    def extract_tables(self) -> List[Dict]:
        """
        提取 PDF 中的所有表格
        
        Returns:
            List[Dict]: 表格列表，每个表格包含位置和内容
        """
        try:
            with pdfplumber.open(self.pdf_path) as pdf:
                all_tables = []
                
                for page_num, page in enumerate(pdf.pages, 1):
                    tables = page.extract_tables()
                    
                    for table_idx, table in enumerate(tables):
                        if table:  # 过滤空表格
                            table_data = {
                                "page": page_num,
                                "table_index": table_idx,
                                "rows": len(table),
                                "columns": len(table[0]) if table else 0,
                                "data": table
                            }
                            all_tables.append(table_data)
                
                self.tables = all_tables
                logger.info(f"成功提取 {len(all_tables)} 个表格")
                return all_tables
                
        except Exception as e:
            logger.error(f"提取 PDF 表格失败: {e}")
            raise
    
    def find_resource_tables(self) -> List[Dict]:
        """
        智能识别资源相关的表格（Indicated/Inferred Resources）
        
        Returns:
            List[Dict]: 可能是资源表格的列表
        """
        tables = self.extract_tables()
        resource_tables = []
        
        # 关键词匹配
        keywords = [
            "indicated", "inferred", "measured", 
            "resource", "reserve", "tonnage", "grade",
            "ore", "metal", "contained", "million tonnes",
            "mt", "g/t", "oz", "gold", "copper"
        ]
        
        for table in tables:
            table_text = str(table.get("data", [])).lower()
            
            # 检查是否包含资源相关关键词
            if any(keyword in table_text for keyword in keywords):
                resource_tables.append(table)
                logger.debug(f"发现潜在资源表格 (Page {table['page']}, Table {table['table_index']})")
        
        logger.info(f"识别到 {len(resource_tables)} 个资源相关表格")
        return resource_tables
    
    def get_full_content(self) -> Dict[str, any]:
        """
        获取 PDF 完整内容（文本 + 表格）
        
        Returns:
            Dict: 包含文本和表格的字典
        """
        text = self.extract_text()
        tables = self.extract_tables()
        
        return {
            "text": text,
            "tables": tables,
            "total_pages": len(text.split("\n\n")) if text else 0,
            "total_tables": len(tables)
        }
    
    @staticmethod
    def table_to_markdown(table_data: List[List[str]]) -> str:
        """
        将表格数据转换为 Markdown 格式
        
        Args:
            table_data: 表格数据（二维列表）
            
        Returns:
            str: Markdown 格式的表格
        """
        if not table_data or not table_data[0]:
            return ""
        
        markdown_lines = []
        
        # 表头
        header = table_data[0]
        markdown_lines.append("| " + " | ".join(str(cell) for cell in header) + " |")
        markdown_lines.append("| " + " | ".join(["---"] * len(header)) + " |")
        
        # 表体
        for row in table_data[1:]:
            markdown_lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
        
        return "\n".join(markdown_lines)
