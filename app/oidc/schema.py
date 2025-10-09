from enum import StrEnum
from typing import Dict, List
from uuid import UUID

from pydantic import BaseModel, SecretStr, constr

from app.helper.hasura.schema import HasuraActionMixin


class TempUserIdType(StrEnum):
    authority = "authorities"
    next_observer = "next_observers"
    next_committee = "next_committees"
    next_observation = "next_observations"


class TempUserInfo(BaseModel):
    source: str
    role_id: UUID
    role: str
    id_type: TempUserIdType | None = None


LOGIN_HINT_DICT = {
    "observer_recommended": TempUserInfo(
        source="next_observer",
        role_id="fe90d89d-5a50-4222-87b0-fadcf0a5db4d",
        role="observer_recommended",
    ),  # 觀察員通知信填寫
    "observer_recommender": TempUserInfo(
        source="observer_inquiry",
        role_id="bb07d967-4f53-4609-b1bc-1b2449241b95",
        role="observer_recommender",
    ),  # 觀察員推薦
    "authority_observer_recommender": TempUserInfo(
        source="observer_inquiry",
        role_id="c38b23f0-c535-49fe-a72b-f137ac5d9e2f",
        role="authority_observer_recommender",
    ),  # 機關觀察員推薦
    "observer_session_invited": TempUserInfo(  ##
        source="next_observer",
        role_id="ed661d27-a49d-4879-85a9-7bb5b3915b88",
        role="observer_session_invited",
    ),  # 觀察員場次意願填寫
    "committee_recommended": TempUserInfo(
        source="next_committee",
        role_id="ba827cf5-d367-4891-8682-a140fb9debaa",
        role="committee_recommended",
    ),  # 稽核委員意願填寫
    "committee_recommender": TempUserInfo(
        source="committee_inquiry",
        role_id="f802db7b-b637-4e5a-9c2e-e9111010ad09",
        role="committee_recommender",
    ),  # 稽核委員推薦
    "authority_committee_recommender": TempUserInfo(
        source="committee_inquiry",
        role_id="59bfba47-5fcb-4dd5-aaff-30647800ece5",
        role="authority_committee_recommender",
    ),  # 機關稽核委員推薦
    "committee_session_invited": TempUserInfo(  ##
        source="next_committee",
        role_id="c02fdd5a-5adc-4c5f-8c13-4214dd241c64",
        role="committee_session_invited",
    ),  # 稽核委員場次意願填寫
    "committee_pre_survey": TempUserInfo(
        source="next_committee",
        role_id="235d049b-3198-402b-b7ea-e10fcc15d907",
        role="committee_pre_survey",
    ),  # 稽核委員行前填寫
    "observer_pre_survey": TempUserInfo(
        source="next_observer",
        role_id="90033d86-99de-4f64-bd73-a592c6b63cda",
        role="observer_pre_survey",
    ),  # 觀察員行前填寫
    "guest_pre_survey": TempUserInfo(
        source="next_committee",
        role_id="8c133660-3c3d-471d-9256-cd25b1a4773a",
        role="guest_pre_survey",
    ),  # 觀摩人員行前填寫
}
LOGIN_HINT_DONGLE_DICT = {
    "committee_onsite_audit": TempUserInfo(  ##
        source="next_committee",
        id_type=TempUserIdType.next_committee,
        role_id="cb6ad6c0-c85b-4f2b-b8a3-3d18809fb914",
        role="committee_onsite_audit",
    ),  # 稽核委員實地稽核
    "observer_onsite_audit": TempUserInfo(  ##
        source="next_observer",
        id_type=TempUserIdType.next_observer,
        role_id="107f2ffb-5d66-4a8f-beb6-e4948d66a2ce",
        role="observer_onsite_audit",
    ),  # 稽核委員實地稽核
    "guest_onsite_audit": TempUserInfo(  ##
        source="next_committee",
        id_type=TempUserIdType.next_committee,
        role_id="4515cc5e-a1eb-4f24-9c85-0bfe44e031ea",
        role="guest_onsite_audit",
    ),  # 稽核委員實地稽核
}


class UsernameMixin(BaseModel):
    username: constr(strip_whitespace=True, max_length=100)


class PasswordMixin(BaseModel):
    password: SecretStr


class UserMixin(BaseModel):
    nickname: constr(strip_whitespace=True, max_length=40)

    class Config:
        orm_mode = True


class CreateUserSchema(UsernameMixin, PasswordMixin, UserMixin):
    authority_id: UUID
    phone_number: str | None = None


class InquiryInfo(BaseModel):
    """一次性登入相關資訊"""

    id: str
    committee_id: str | None = None
    next_committee_id: str | None = None
    observer_id: str | None = None
    next_observer_id: str | None = None
    recommender_committee_inquiries_id: str | None = None
    recommender_observer_inquiries_id: str | None = None


class UserResp(BaseModel):
    id: str
    hashed_password: str


class UserSchema(BaseModel):
    id: str
    email: str
    nickname: str
    is_admin: bool
    username: str
    type: str
    role: str | None = None


class Detail(BaseModel):
    detail: str


class ScopeSchema(BaseModel):
    name: str
    is_show: bool = False
    description: str = ""


# refresh
class IdTokenClaims(BaseModel):
    jti: str
    iss: str
    sub: str
    aud: List[str]
    iat: str
    exp: str
    rat: str
    auth_time: str
    acr: str


class IdToken(BaseModel):
    id_token_claims: IdTokenClaims
    subject: str


class Session(BaseModel):
    id_token: IdToken
    client_id: str
    consent_challenge: str
    kid: str


class RefreshSchema(BaseModel):
    subject: str
    client_id: str
    session: Session
    granted_scopes: List[str]


class RefreshResp(BaseModel):
    session: Dict[str, Dict]


class ChangePasswordArgs(BaseModel):
    old_pwd: SecretStr
    new_pwd: SecretStr


class ChangePasswordArgsReq(HasuraActionMixin):
    input: ChangePasswordArgs


class ResetUserPasswordArg(BaseModel):
    user_id: UUID
    password: SecretStr


class HasuraResetUserPasswordReq(HasuraActionMixin):
    input: ResetUserPasswordArg


class UserId(BaseModel):
    user_id: UUID
