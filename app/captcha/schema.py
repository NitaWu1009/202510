from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class CaptchaBase(BaseModel):
    captcha_id: UUID
    captcha_image_base64_str: str
    expire_at: datetime
