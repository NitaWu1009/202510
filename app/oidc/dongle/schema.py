from uuid import UUID

from pydantic import BaseModel

from app.schema import Detail


class CredentialBase(BaseModel):
    credential_id: str
    credential_info: dict


class RegisterSessionCredentialReq(BaseModel):
    """註冊驗證資訊 Req"""

    audit_session_ids: list[UUID]
    credential: CredentialBase


class RegisterSessionCredentialResp(Detail):
    """註冊驗證資訊 Response"""

    succ_sessions: list[UUID]
    failed_sessions: list[UUID]


class CredentialIds(BaseModel):
    """驗證碼列表"""

    credential_ids: list[str]
    credential_info: dict


class SuccessVerify(BaseModel):
    code: str
