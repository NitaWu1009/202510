import logging
import os
import shlex
import subprocess
import unicodedata
import zipfile
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

import chardet
import pandas as pd
from docx import Document
from fastapi import HTTPException, status
from fastapi.responses import StreamingResponse
from odf.opendocument import load as odf_load
from odf.text import P
from pypdf import PdfReader
from striprtf.striprtf import rtf_to_text

from app.core.config import MEDIA_DIR, PROJECT_ROOT
from app.data_search.schemas import ALLOW_EXT
from app.helper.generate.schema import FileType
from app.helper.generate.watermark import add_watermark_to_pdf
from app.helper.utlis import get_dt_now_with_tz

from .schema import DownloadDocSchema


def read_pdf(file_path: str):
    """讀取 PDF 檔案內容"""
    content = []
    try:
        reader = PdfReader(file_path)
        for page in reader.pages:
            content.append(page.extract_text())
        return "\n".join(content)
    except Exception as e:
        raise RuntimeError(f"讀取 PDF 錯誤: {e}")


def read_csv(file_path: str):
    """讀取 CSV 檔案內容"""
    try:
        df = pd.read_csv(file_path)
        return df.to_string()
    except Exception as e:
        raise RuntimeError(f"讀取 CSV 錯誤: {e}")


def read_excel(file_path: str):
    """讀取 Excel 檔案內容 (支援 .xlsx 和 .xls)"""
    try:
        df = pd.read_excel(file_path, engine="openpyxl")
        if df.empty:
            return " ".join(df.columns)
        return df.to_string(index=False)
    except Exception as e:
        raise RuntimeError(f"讀取 Excel 錯誤: {e}")


def read_docx(file_path: str):
    """讀取 DOCX, DOC 檔案內容"""
    content = []
    try:
        doc = Document(file_path)
        for para in doc.paragraphs:
            content.append(para.text)
        return "\n".join(content)
    except Exception as e:
        raise RuntimeError(f"讀取 DOCX/DOC 錯誤: {e}")


def get_text_from_element(element):
    """遞迴取得 ODF 文件中的文字內容"""
    text_content = []
    for child in element.childNodes:
        if child.nodeType == child.TEXT_NODE:
            text_content.append(child.data)
        elif child.nodeType == child.ELEMENT_NODE:
            # 遞迴處理子元素
            text_content.append(get_text_from_element(child))
    return "".join(text_content)


def read_odt_ods(file_path: str):
    """讀取 ODT, ODS 檔案內容"""
    content = []
    try:
        doc = odf_load(file_path)

        # 遍歷所有段落元素 <text:p>
        for paragraph in doc.getElementsByType(P):
            # 提取段落文字內容
            content.append(get_text_from_element(paragraph))

        return "\n".join(content)
    except Exception as e:
        raise RuntimeError(f"讀取 ODT/ODS 錯誤: {e}")


def read_rtf(file_path: str):
    """讀取 DOCX 檔案內容"""
    content = []
    try:
        doc = Document(file_path)
        for para in doc.paragraphs:
            content.append(para.text)
        return "\n".join(content)
    except Exception as e:
        raise RuntimeError(f"讀取 DOCX 錯誤: {e}")


def unrtf(fpath: Path) -> str:
    try:
        cmd = f"unrtf --rtf {fpath}"
        p_rtn = subprocess.check_output(shlex.split(cmd))

        # clean wmf temp file
        dir_name = Path(PROJECT_ROOT).parents[0]
        files = os.listdir()
        for f in files:
            if "wmf" in Path(f).suffix:
                os.remove(os.path.join(dir_name, f))
        return rtf_to_text(p_rtn.decode())
    except Exception as e:
        raise RuntimeError(f"讀取 RTF 錯誤: {e}")


def extract_doc(file_path: str):
    """根據檔案類型選擇對應的讀取函數"""
    ext = os.path.splitext(file_path)[-1].lower()
    try:
        if ext == ".pdf":
            return read_pdf(file_path)
        elif ext == ".csv":
            return read_csv(file_path)
        elif ext in [".xls", ".xlsx"]:
            return read_excel(file_path)
        elif ext in [".docx", ".doc"]:
            return read_docx(file_path)
        elif ext in [".ods", ".odt"]:
            return read_odt_ods(file_path)
        elif ext == ".rtf":
            return unrtf(file_path)
    except RuntimeError as e:
        logging.error(e)
        raise RuntimeError(f"讀取 {file_path} 發生錯誤: {e}")
    raise ValueError(f"不支援的檔案格式: {ext}")


def get_keyword_num(keyword: str, content: str) -> int:
    content = unicodedata.normalize("NFC", content)
    keyword = unicodedata.normalize("NFC", keyword)
    return content.count(keyword)


def unzip_file(zip_bytes: BytesIO, dir_path: str) -> list[str]:
    """從記憶體解壓縮 zip 檔案，將檔案存入指定資料夾，並回傳解壓後的檔案名稱列表"""
    if not os.path.exists(dir_path):
        os.makedirs(dir_path)

    fnames = []
    with zipfile.ZipFile(zip_bytes, "r") as zip_ref:
        for zip_info in zip_ref.infolist():
            raw_name = zip_info.filename
            # 嘗試從 bytes 判斷編碼再 decode
            try:
                raw_bytes = raw_name.encode("cp437")
                detected = chardet.detect(raw_bytes)
                filename = raw_bytes.decode(
                    detected["encoding"] or "utf-8", errors="replace"
                )
            except Exception:
                filename = raw_name

            # 過濾掉 macOS 的隱藏檔案
            if filename.startswith("__MACOSX") or filename.startswith("._"):
                continue

            file_path = Path(dir_path, filename)
            ext = Path(file_path).suffix.lower()
            if ext not in ALLOW_EXT:
                continue
            if not is_safe_path(dir_path, file_path):
                continue
            fnames.append(filename)
            # 解壓縮文件
            with zip_ref.open(zip_info) as source, open(file_path, "wb") as target:
                target.write(source.read())
    return fnames


def is_safe_path(base_dir: Path, target_path: Path) -> bool:
    """確認 target_path 是否仍在 base_dir 之下（防止 Zip Slip）"""
    try:
        base_dir = base_dir.resolve()
        target_path = target_path.resolve()
        return base_dir in target_path.parents or base_dir == target_path
    except RuntimeError:
        return False


async def return_stream_depends_path(
    fpath: Path, fname: str, username: str
) -> StreamingResponse:
    """回傳固定名稱之文件（使用者上傳的）"""
    fpath = MEDIA_DIR / fpath
    if not fpath.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found.")

    file = open(fpath, mode="rb")
    logging.info("為檔案添加浮水印")
    if Path(fpath).suffix == FileType.pdf:
        now = get_dt_now_with_tz()
        file = add_watermark_to_pdf(
            BytesIO(file.read()), f"{username} {now.strftime('%Y-%m-%d %H:%M')}"
        )
    headers = {
        "Content-Disposition": "attachment; filename*=utf-8''{}".format(quote(fname))
    }
    return StreamingResponse(file, headers=headers)


async def return_zip_file(
    data: list[DownloadDocSchema], username: str
) -> StreamingResponse:
    """將檔案匯出成 .zip 檔案"""
    zip_buffer = BytesIO()

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for d in data:
            fpath = MEDIA_DIR / d.fpath
            if not fpath.exists():
                logging.error(f"檔案不存在：{fpath}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"檔案不存在：{d.fname}",
                )
            file_ext = fpath.suffix.lower()
            arcname = fpath.name

            with open(fpath, "rb") as f:
                file_bytes = BytesIO(f.read())

            # 對 PDF 加浮水印
            if file_ext == ".pdf":
                now = get_dt_now_with_tz()
                watermark_text = f"{username} {now.strftime('%Y-%m-%d %H:%M')}"
                watermarked_file = add_watermark_to_pdf(file_bytes, watermark_text)
                watermarked_file.seek(0)

                # 加入 zip
                zip_file.writestr(arcname, watermarked_file.read())

            else:
                file_bytes.seek(0)
                zip_file.writestr(arcname, file_bytes.read())

    zip_buffer.seek(0)

    headers = {"Content-Disposition": "attachment; filename=download.zip"}
    return StreamingResponse(zip_buffer, media_type="application/zip", headers=headers)


def zip_attachments(attachments: list[tuple[BytesIO, str]]) -> BytesIO:
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for file_bytes, filename in attachments:
            zip_file.writestr(filename, file_bytes.getvalue())
    zip_buffer.seek(0)
    return zip_buffer
