# import pandas as pd
import subprocess
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from docx import Document
from docx.shared import Inches
from fastapi import UploadFile
from openpyxl import Workbook

from app.helper.utlis import get_dt_now_with_tz

from .schema import FileType
from .watermark import add_watermark_to_pdf


def get_media_type_for_file_type(file_type: FileType) -> str:
    """
    Get the appropriate media type for a given file type

    Args:
        file_type: The file type

    Returns:
        str: The appropriate media type
    """
    media_types = {
        FileType.xlsx: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        FileType.csv: "text/csv",
        FileType.docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        FileType.pdf: "application/pdf",
        FileType.odt: "application/vnd.oasis.opendocument.text",
        FileType.ods: "application/vnd.oasis.opendocument.spreadsheet",
    }

    return media_types.get(file_type, "application/octet-stream")


def generate_excel_with_table(title: str, table_titles: list, table_data: list):
    """genarate csv, xlsx file"""
    wb = Workbook()
    ws = wb.active
    ws.title = title
    ws.append(table_titles)
    for d in table_data:
        ws.append(d)

    wb_bytes = BytesIO()
    wb.save(wb_bytes)

    wb_bytes.seek(0)
    return wb_bytes


def generate_word_with_table(title: str, table_titles: list, table_data: list):
    """generate docx file with landscape orientation"""
    doc = Document()
    section = doc.sections[0]

    new_width, new_height = section.page_height, section.page_width
    section.page_width = new_width
    section.page_height = new_height

    # add title
    doc.add_heading(title, level=1)

    # create table
    num_cols = len(table_titles)
    table = doc.add_table(rows=1, cols=num_cols)
    table.style = "Table Grid"

    # set table header
    header_cells = table.rows[0].cells
    for i, header in enumerate(table_titles):
        header_cells[i].text = header

    # fill data
    for row_data in table_data:
        cells = table.add_row().cells
        for i, value in enumerate(row_data):
            cells[i].text = str(value)

    # set table width
    column_widths = [Inches(2) for _ in range(num_cols)]
    for col_idx, width in enumerate(column_widths):
        for row in table.rows:
            row.cells[col_idx].width = width

    # save file
    doc_bytes = BytesIO()
    doc.save(doc_bytes)
    doc_bytes.seek(0)

    return doc_bytes


def convert_docx_to_pdf_odt(docx_bytes: BytesIO, ext: str):
    """docx to pdf/odt"""

    with TemporaryDirectory() as temp_dir:
        ts = int(datetime.now(timezone.utc).timestamp())
        docx_path = f"{temp_dir}/{ts}.docx"
        output_path = f"{temp_dir}/{ts}.{ext}"

        # save to file
        with open(docx_path, "wb") as f:
            f.write(docx_bytes.getvalue())

        # convert by libreoffice
        subprocess.run(
            [
                "libreoffice",
                "--headless",
                "--convert-to",
                ext,
                docx_path,
                "--outdir",
                temp_dir,
            ],
            check=True,
        )

        # read output file
        with open(output_path, "rb") as f:
            converted_bytes = BytesIO(f.read())
        converted_bytes.seek(0)

        return converted_bytes


def convert_docx_to_pdf_odt_with_specific_output_path(
    docx_bytes: BytesIO, output_filepath: Path
) -> Path:
    """
    將 DOCX 檔案轉換為 PDF 或 ODT，並儲存到指定的輸出路徑。

    Args:
        docx_bytes (BytesIO): 包含 DOCX 檔案內容的 BytesIO 物件。
        output_filepath (Path): 指定的輸出檔案完整路徑 (例如：Path('/path/to/my_document.pdf'))。

    Returns:
        Path: 轉換後檔案的完整路徑。

    Raises:
        ValueError: 如果輸出檔案類型無效或轉換失敗。
        subprocess.CalledProcessError: 如果 LibreOffice 轉換命令失敗。
    """
    # 檢查輸出檔案的副檔名是否為 .pdf 或 .odt
    ext = output_filepath.suffix.lstrip(".").lower()
    if f".{ext}" not in [FileType.pdf, FileType.odt]:
        raise ValueError(
            f"不支援的輸出檔案類型：'{output_filepath.suffix}'。僅支援 .pdf 或 .odt。"
        )

    with TemporaryDirectory() as temp_dir:
        # 產生一個唯一的臨時 DOCX 檔案路徑
        ts = int(datetime.now(timezone.utc).timestamp())
        temp_docx_path = Path(temp_dir) / f"{ts}.docx"

        # 確保輸出目錄存在
        output_filepath.parent.mkdir(parents=True, exist_ok=True)

        # 將 BytesIO 中的 DOCX 內容寫入臨時檔案
        with open(temp_docx_path, "wb") as f:
            f.write(docx_bytes.getvalue())

        # 使用 LibreOffice 進行轉換
        subprocess.run(
            [
                "libreoffice",
                "--headless",  # 無頭模式 (不顯示 UI)
                "--convert-to",
                ext,  # 指定轉換的目標格式 (pdf 或 odt)
                str(temp_docx_path),  # 輸入 DOCX 檔案路徑
                "--outdir",
                str(output_filepath.parent),  # 指定輸出目錄
            ],
            check=True,  # 如果命令返回非零狀態碼，則拋出 CalledProcessError
            capture_output=True,  # 捕捉標準輸出和錯誤輸出
            text=True,  # 將輸出解碼為文本
        )
        # rename LibreOffice自動產的檔名為 customized
        actual_output = output_filepath.parent / f"{ts}.{ext}"
        if actual_output != output_filepath:
            actual_output.rename(output_filepath)

    # 轉換成功後，直接返回指定的輸出路徑
    # LibreOffice 會將檔案直接寫入 output_filepath，所以我們不需要再讀取它
    if not output_filepath.exists():
        print(f"轉換後的檔案不存在於預期路徑: {output_filepath}")
        raise FileNotFoundError(f"轉換後的檔案不存在於預期路徑: {output_filepath}")

    return output_filepath


def convert_xlsx_to_ods(xlsx_bytes: BytesIO):
    """xlsx file to ods file"""
    # read xlsx
    df = pd.read_excel(xlsx_bytes, engine="openpyxl")
    ods_bytes = BytesIO()

    # save to ods
    df.to_excel(ods_bytes, engine="odf")
    ods_bytes.seek(0)

    return ods_bytes


def generate_file_with_table(
    file_type: FileType, title: str, table_titles: list, table_data: list, username: str
):
    """generate file"""

    # generate file
    if file_type in [FileType.csv, FileType.xlsx]:
        return generate_excel_with_table(title, table_titles, table_data)
    if file_type in [FileType.docx]:
        return generate_word_with_table(title, table_titles, table_data)
    if file_type == FileType.ods:
        xlsx_byte_file = generate_excel_with_table(title, table_titles, table_data)
        return convert_xlsx_to_ods(xlsx_byte_file)
    if file_type == FileType.odt:
        docx_byte_file = generate_word_with_table(title, table_titles, table_data)
        return convert_docx_to_pdf_odt(docx_byte_file, file_type)
    if file_type == FileType.pdf:
        docx_byte_file = generate_word_with_table(title, table_titles, table_data)
        byte_file = convert_docx_to_pdf_odt(docx_byte_file, file_type)

        # add watermark
        now = get_dt_now_with_tz()
        return add_watermark_to_pdf(
            byte_file, f"{username} {now.strftime('%Y-%m-%d %H:%M')}"
        )


async def save_document(fpath: Path, file: UploadFile) -> None:
    """Write file to disk"""
    fpath.parent.mkdir(parents=True, exist_ok=True)
    with open(fpath, "wb") as f:
        content = await file.read()
        f.write(content)
