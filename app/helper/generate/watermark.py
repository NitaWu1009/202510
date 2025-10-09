from io import BytesIO

import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont

from app.fonts import FONTS_PATH


def generate_watermark_image(
    text, angle: int = 30, img_size=(800, 600), max_font_size=200
):
    """根據文字長度動態調整字體大小，生成浮水印圖片"""
    # create img
    img = Image.new("LA", img_size, (0, 0))  # 黑色透明背景（灰階+Alpha）
    draw = ImageDraw.Draw(img)

    # set default font size
    font_size = max_font_size
    font_path = FONTS_PATH / "NotoSans-VariableFont_wdth,wght.ttf"
    try:
        font = ImageFont.truetype(font_path, font_size)
    except IOError:
        font = ImageFont.load_default()

    # get text size
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    # adjust font size depends img size
    while text_width > img_size[0] - 5 or text_height > img_size[1] - 5:  # 留一些邊距
        font_size -= 1
        try:
            font = ImageFont.truetype(font_path, font_size)
        except IOError:
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

    # get position
    position = ((img_size[0] - text_width) // 2, (img_size[1] - text_height) // 2)

    # set color
    draw.text(position, text, fill=(50, 100), font=font)  # (亮度, 透明度)

    img = img.rotate(angle, expand=True)

    # 裁切空白邊
    cropped_bbox = img.getbbox()
    if cropped_bbox:
        img = img.crop(cropped_bbox)

    # save img
    img_bytes = BytesIO()
    img.save(img_bytes, format="PNG", optimize=True)
    img_bytes.seek(0)

    return img_bytes


def add_watermark_to_pdf(pdf_bytes: BytesIO, text: str, angle: int = 30):
    """在 PDF 加入浮水印（直式/橫式都支援）"""

    doc = fitz.open(stream=pdf_bytes.getvalue(), filetype="pdf")
    watermark_img = generate_watermark_image(text, angle)  # 回傳 BytesIO (透明 PNG)

    # 將浮水印貼到實際頁面可視區域中央（不受 rotation 影響）
    img = fitz.open("png", watermark_img.getvalue())
    img_width, img_height = img[0].rect.width, img[0].rect.height

    for page in doc:
        rect = page.rect

        # 將圖片按比例縮放以符合頁面大小
        scale_x = rect.width * 0.8 / img_width
        scale_y = rect.height * 0.8 / img_height
        scale = min(scale_x, scale_y)

        # 計算圖片貼上的範圍（置中）
        img_display_width = img_width * scale
        img_display_height = img_height * scale

        x0 = (rect.width - img_display_width) / 2
        y0 = (rect.height - img_display_height) / 2
        x1 = x0 + img_display_width
        y1 = y0 + img_display_height

        img_rect = fitz.Rect(x0, y0, x1, y1)

        # 插入浮水印圖
        page.insert_image(img_rect, stream=watermark_img.getvalue(), overlay=True)

    output_pdf = BytesIO()
    doc.save(output_pdf)
    output_pdf.seek(0)
    return output_pdf
