import base64
from datetime import timedelta

from fastapi import APIRouter, Request

from app.helper.graphql.client import get_gql_client
from app.helper.utlis import get_dt_now_with_tz

from .resources import generate_captcha_image, generate_captcha_text
from .schema import CaptchaBase

router = APIRouter()


@router.get("")
async def get_captcha(request: Request):
    expire_at = get_dt_now_with_tz() + timedelta(minutes=5)
    captcha_text = generate_captcha_text()
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/captcha/gql/insert_captcha.gql",
            {"expire_at": expire_at, "text": captcha_text},
        )
        captcha_code = resp["insert_captcha_codes_one"]

    # 建立圖片並轉 base64
    image_data = generate_captcha_image(captcha_text)  # 回傳 BytesIO
    base64_str = base64.b64encode(image_data.getvalue()).decode("utf-8")

    return CaptchaBase(
        captcha_id=captcha_code["id"],
        captcha_image_base64_str=f"data:image/png;base64,{base64_str}",
        expire_at=expire_at,
    )
