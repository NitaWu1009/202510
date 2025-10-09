import random
import string
from uuid import UUID

from captcha.image import ImageCaptcha

from app.helper.graphql.client import get_gql_client


# 產生隨機驗證碼文字
def generate_captcha_text(length=5):
    """產生亂碼"""
    chars = string.ascii_uppercase + string.digits  # A-Z + 0-9
    return "".join(random.choices(chars, k=length))


# 產生圖片
def generate_captcha_image(text: str):
    """將文字轉為 captcha 圖片"""
    image = ImageCaptcha(width=160, height=60)
    data = image.generate(text)
    return data


async def verify_captcha(captcha_id: UUID, captcha_code: str):
    """驗證是否有對應的 captcha_code"""
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/captcha/gql/get_captcha.gql",
            {"id": captcha_id, "text": captcha_code},
        )
        captcha_code = resp["captcha_codes"]
    if not captcha_code:
        return False
    return True
