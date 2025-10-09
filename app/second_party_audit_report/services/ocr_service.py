import logging
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


async def extract_text_from_pdf(pdf_path: Path) -> Optional[str]:
    """
    從 PDF 檔案中提取文字內容

    Args:
        pdf_path: PDF 檔案路徑

    Returns:
        str: 提取的文字內容，如果失敗則返回 None
    """
    try:
        # 開啟 PDF 檔案
        doc = fitz.open(pdf_path)
        extracted_text = []

        for page_num in range(len(doc)):
            page = doc.load_page(page_num)

            # 提取文字內容（包含可搜尋的文字和圖片中的文字）
            text = page.get_text()

            # 如果沒有文字內容，嘗試獲取圖片文字
            if not text.strip():
                try:
                    # 獲取頁面上的文字塊和圖片
                    text_dict = page.get_text("dict")
                    for block in text_dict.get("blocks", []):
                        if "lines" in block:
                            for line in block["lines"]:
                                for span in line.get("spans", []):
                                    text += span.get("text", "")
                except Exception as e:
                    logger.warning(f"無法從頁面 {page_num + 1} 提取詳細文字: {str(e)}")

            if text.strip():
                extracted_text.append(text.strip())

        doc.close()

        if extracted_text:
            full_text = "\n".join(extracted_text)
            logger.info(f"成功從 PDF 提取 {len(full_text)} 個字符")
            return full_text
        else:
            logger.warning("PDF 中沒有找到可提取的文字內容")
            return "（此 PDF 檔案中未能提取到文字內容，可能包含掃描的圖片）"

    except Exception as e:
        logger.error(f"PDF 文字提取失敗: {str(e)}")
        return None


def validate_pdf_file(file_content: bytes, filename: str) -> bool:
    """
    驗證是否為有效的 PDF 檔案

    Args:
        file_content: 檔案內容
        filename: 檔案名稱

    Returns:
        bool: True 如果是有效的 PDF 檔案
    """
    try:
        # 檢查檔案副檔名
        if not filename.lower().endswith(".pdf"):
            return False

        # 檢查 PDF 檔案頭
        if not file_content.startswith(b"%PDF-"):
            return False

        # 嘗試用 PyMuPDF 開啟檔案
        doc = fitz.open(stream=file_content, filetype="pdf")
        doc.close()

        return True

    except Exception as e:
        logger.error(f"PDF 驗證失敗: {str(e)}")
        return False
