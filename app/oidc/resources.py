import logging
import re
from datetime import datetime, timedelta
from uuid import UUID

import bcrypt
from fastapi import HTTPException, status
from ory_hydra_client.models import AcceptOAuth2ConsentRequestSession

from app.helper.graphql.client import get_gql_client
from app.helper.utlis import get_dt_now_with_tz
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .schema import (
    LOGIN_HINT_DICT,
    LOGIN_HINT_DONGLE_DICT,
    InquiryInfo,
    ScopeSchema,
    TempUserIdType,
    UserResp,
    UserSchema,
)

SCOPE_MAP = {
    "email": "取得您的信箱",
}
MAX_LOGIN_RETRIES_NUMBER = 5
LOCK_DURATION = 15


async def get_hashed_password(password: str) -> str:
    """取得加密後的密碼"""
    return bcrypt.hashpw(
        password=password.encode("utf-8"), salt=bcrypt.gensalt()
    ).decode("utf-8")


# Check if the provided password matches the stored password (hashed)
async def is_password_match(plain_password: str, hashed_password: str) -> bool:
    """密碼驗證"""
    return bcrypt.checkpw(
        password=plain_password.encode("utf-8"),
        hashed_password=hashed_password.encode("utf-8"),
    )


async def is_username_exist(username: str) -> bool:
    """檢查帳號是否存在"""
    async with get_gql_client() as c:
        result = await c.execute(
            "app/oidc/gql/username_exist.gql", {"username": username}
        )
        return result["user_aggregate"]["aggregate"]["count"] > 0


async def create_user(
    username: str,
    email: str,
    nickname: str,
    password: str,
    authority_id: UUID,
    phone_number: str | None = None,
) -> UUID:
    """建立使用者"""
    user = {
        "username": username,
        "email": email,
        "nickname": nickname,
        "hashed_password": await get_hashed_password(password),
        "authority_id": authority_id,
    }
    if phone_number:
        user.update({"phone_number": phone_number})
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/oidc/gql/create_user.gql",
            {"user": user},
        )
    return resp["insert_user_one"]["id"]


def verify_user_by_dongle_verification_code(
    dongle_verification_code: dict,
    login_hint: str,
    email: str | None = None,
    id: UUID | None = None,
):
    """從 getVerificationCode return 的 dongle_credential 拿到對應的 user id"""

    for credential_session in dongle_verification_code["dongle_credential"][
        "dongle_credential_audit_sessions"
    ]:
        session = credential_session["audit_session"]
        user_details = []
        if session["is_deleted"]:
            continue
        if login_hint == "committee_onsite_audit":
            for session_next_committee in session["audit_session_next_committees"]:
                if session_next_committee["is_deleted"]:
                    continue
                if not session_next_committee["is_selected"]:
                    continue
                if session_next_committee["type"] == "visitor":
                    continue
                next_committee = session_next_committee["next_committee"]
                if next_committee["is_deleted"]:
                    continue
                if not next_committee["email"]:
                    continue
                user_details.append(
                    {
                        "id": next_committee["id"],
                        "email": next_committee["email"],
                        "audit_session_id": session["id"],
                    }
                )
        elif login_hint == "observer_onsite_audit":
            for session_next_observer in session["audit_session_next_observers"]:
                if session_next_observer["is_deleted"]:
                    continue
                if not session_next_observer["is_selected"]:
                    continue
                next_observer = session_next_observer["next_observer"]
                if next_observer["is_deleted"]:
                    continue
                if not next_observer["email"]:
                    continue
                user_details.append(
                    {
                        "id": next_observer["id"],
                        "email": next_observer["email"],
                        "audit_session_id": session["id"],
                    }
                )
        elif login_hint == "guest_onsite_audit":
            for session_next_committee in session["audit_session_next_committees"]:
                if session_next_committee["is_deleted"]:
                    continue
                if not session_next_committee["is_selected"]:
                    continue
                if session_next_committee["type"] == "committee":
                    continue
                next_committee = session_next_committee["next_committee"]
                if next_committee["is_deleted"]:
                    continue
                if not next_committee["email"]:
                    continue
                user_details.append(
                    {
                        "id": next_committee["id"],
                        "email": next_committee["email"],
                        "audit_session_id": session["id"],
                    }
                )

    # verify email
    if id:
        for user in user_details:
            if user["id"] == id:
                return user
    if email:
        for user in user_details:
            if user["email"].strip() == email.strip():
                return user
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="email 驗證失敗")


async def get_user_by_id(id: str) -> UserSchema:
    """取得使用者資料"""
    async with get_gql_client() as c:
        result = await c.execute("app/oidc/gql/get_user_by_id.gql", {"id": id})
        return UserSchema(**result["user_by_pk"])


async def get_temp_user_by_id_role(payload):
    """透過 session 的資料拿到對應的 UserSchema"""
    email = ""
    # TODO 如果會用到信箱的話再用 role 根據權限去撈對應角色的信箱，沒的話先 pending
    return UserSchema(
        id=payload["https://hasura.io/jwt/claims"]["x-hasura-user-id"],
        email=email,
        nickname=payload["nickname"],
        is_admin=False,
        username=payload["https://hasura.io/jwt/claims"]["x-hasura-username"],
        type="",
    )


def is_login_lock(user: dict) -> bool:
    """
    檢查使用者是否因登入失敗次數過多而被鎖定
    """
    failed_count = user["failed_count"]
    if failed_count < MAX_LOGIN_RETRIES_NUMBER:
        return False

    last_failed_at = datetime.strptime(user["last_failed_at"], "%Y-%m-%dT%H:%M:%S.%f%z")

    now = get_dt_now_with_tz()

    # 已達到上限 > 判斷是否仍在鎖定期內
    if (now - last_failed_at) <= timedelta(minutes=LOCK_DURATION):
        return True

    return False


async def auth_user(username: str, password: str) -> UserResp:
    """認證使用者"""
    async with get_gql_client() as c:
        result = await c.execute("app/oidc/gql/get_users.gql", {"username": username})

        await insert_logs_to_db(
            user_name="一般登入",
            log_code=LogCode.LOGIN_FAIL,
            data={"username": username},
            extra_text="找不到帳號",
        )

        if len(result["user"]) == 0:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                "找不到帳號",
            )

        if len(result["user"]) > 1:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "Multiple users selected",
            )

        user = UserResp(**result["user"][0])

    if is_login_lock(result["user"][0]):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "登入失敗次數過多，請稍後再試",
        )

    if not (await is_password_match(password, user.hashed_password)):
        await insert_logs_to_db(
            user_id=user.id,
            user_name=username,
            log_code=LogCode.LOGIN_FAIL,
            data={"username": username},
            extra_text="密碼不符",
        )
        failed_count = result["user"][0]["failed_count"] + 1
        data = {}
        if failed_count == 1:
            data.update({"first_failed_at": "now()"})
        else:
            data.update({"last_failed_at": "now()"})
        async with get_gql_client() as c:
            await c.execute(
                "app/oidc/gql/update_login_failed_count.gql",
                {"id": user.id, "set_data": data},
            )
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "密碼不符",
        )
    await insert_logs_to_db(
        user_id=user.id,
        user_name=username,
        log_code=LogCode.LOGIN_SUCC,
        data={"username": username},
    )
    return user


async def sso_auth_user(username: str, password: str) -> UserResp:
    """認證SSO使用者"""
    async with get_gql_client() as c:
        result = await c.execute("app/oidc/gql/get_users.gql", {"username": username})

        await insert_logs_to_db(
            user_name="一般登入",
            log_code=LogCode.SSO_LOGIN_FAIL,
            data={"username": username},
            extra_text="找不到帳號",
        )

        if len(result["user"]) == 0:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                "找不到帳號",
            )

        if len(result["user"]) > 1:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "Multiple users selected",
            )

        user = UserResp(**result["user"][0])

    if is_login_lock(result["user"][0]):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "登入失敗次數過多，請稍後再試",
        )

    if not (await is_password_match(password, user.hashed_password)):
        await insert_logs_to_db(
            user_id=user.id,
            user_name=username,
            log_code=LogCode.SSO_LOGIN_FAIL,
            data={"username": username},
            extra_text="密碼不符",
        )
        failed_count = result["user"][0]["failed_count"] + 1
        data = {}
        if failed_count == 1:
            data.update({"first_failed_at": "now()"})
        else:
            data.update({"last_failed_at": "now()"})
        async with get_gql_client() as c:
            await c.execute(
                "app/oidc/gql/update_login_failed_count.gql",
                {"id": user.id, "set_data": data},
            )
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "密碼不符",
        )
    await insert_logs_to_db(
        user_id=user.id,
        user_name=username,
        log_code=LogCode.SSO_LOGIN_SUCC,
        data={"username": username},
    )
    return user


async def get_auth_session(
    user: UserSchema, *, scope: list[str], login_hint: str, page: str
) -> AcceptOAuth2ConsentRequestSession:
    """取得 jwt claims"""
    session = {
        "id": user.id,
        "nickname": user.nickname,
        "login_hint": login_hint,
        "page": page,
    }
    if "email" in scope:
        session["email"] = user.email

    allow_roles = ["user"]
    default_role = "user"
    if user.is_admin:
        default_role = "super_user"
        allow_roles = ["user", "super", "super_user"]
    session["https://hasura.io/jwt/claims"] = {
        "x-hasura-allowed-roles": allow_roles,
        "x-hasura-default-role": default_role,
        "x-hasura-user-id": user.id,
        "x-hasura-username": user.username,
        "x-hasura-allow-user-ids": str(
            {
                user.id,
            }
        ).replace(
            "'", ""
        ),  # NOTE: this for test hasura valiator
    }
    return AcceptOAuth2ConsentRequestSession(access_token=session, id_token=session)


def get_login_hint(acr_values: list) -> tuple[str, str, str]:
    """取得登入提示"""
    login_type, login_hint, page, code = "default", "default", "default", None
    try:
        acr_value = acr_values[0]
    except:
        return login_type, login_hint, page, code
    print(f"get_login_hint {acr_value=}")
    if acr_value == "default":
        login_type = "default"
        try:
            hints = acr_value.split(":")
            page = hints[1]
        except:
            return login_type, login_hint, page, code

    elif acr_value.startswith("sso:"):
        login_type = "sso"
        try:
            hints = acr_value.split(":")
            page = hints[1]
        except:
            return login_type, login_hint, page, code
    elif acr_value.startswith("otp:"):
        login_type = "otp"
        try:
            hints = acr_value.split(":")
            login_hint, page = hints[1], hints[2]
        except:
            return login_type, login_hint, page, code
    elif acr_value.startswith("dongle:"):
        login_type = "dongle"
        try:
            hints = acr_value.split(":")
            login_hint, page, code = (
                hints[1],
                hints[2],
                hints[3] if len(hints) == 4 else None,
            )
        except:
            return login_type, login_hint, page, code
    return login_type, login_hint, page, code


async def verify_observer_access_code(code: str) -> dict:
    """
    驗證觀察員存取碼並取得相關觀察員資料

    Args:
        code: 要驗證的存取碼

    Returns:
        包含觀察員資料的字典，若驗證失敗則拋出例外
    """
    try:
        async with get_gql_client() as client:
            resp = await client.execute(
                "app/observer/gql/get_access_code.gql",
                {"code": code},
            )

        codes = resp.get("inquiry_access_code", [])

        if not codes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="無效的存取碼"
            )

        code_entry = codes[0]
        expired_at = datetime.fromisoformat(code_entry["expired_at"])

        # Check if code has expired
        if expired_at < get_dt_now_with_tz():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="存取碼已過期"
            )

        return code_entry
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"驗證存取碼時發生錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="驗證存取碼失敗",
        )


async def get_access_code_info_by_id(access_code_id: UUID):
    async with get_gql_client() as client:
        resp = await client.execute(
            "app/oidc/gql/get_access_code_by_id.gql",
            {"id": access_code_id},
        )

    return resp["inquiry_access_code_by_pk"]


async def get_otp_user_info(
    id_inquiry: UUID, login_hint: str
) -> tuple[TempUserIdType, UUID, InquiryInfo]:
    """取得一次性登入的 user unfo"""
    inquiry_info = await get_access_code_info_by_id(id_inquiry)
    if login_hint in [
        "observer_recommended",
        "observer_session_invited",
        "observer_pre_survey",
        "observer_onsite_audit",
    ]:
        return (
            TempUserIdType.next_observer,
            inquiry_info["next_observer_id"],
            InquiryInfo(**inquiry_info),
            inquiry_info["next_observer"]["name"],
        )

    if login_hint in ["observer_recommender", "authority_observer_recommender"]:
        inquiries = inquiry_info["observer_inquiry"]
        print(f"{inquiries=}")
        if inquiries["authority_id"]:
            return (
                TempUserIdType.authority,
                inquiries["authority_id"],
                InquiryInfo(**inquiry_info),
                inquiries["authority"]["authority_name"],
            )
        if inquiries["pre_observer_id"]:
            return (
                TempUserIdType.next_observer,
                inquiries["pre_observer_id"],
                InquiryInfo(**inquiry_info),
                inquiries["pre_observer"]["name"],
            )

    if login_hint in [
        "committee_recommended",
        "committee_session_invited",
        "committee_pre_survey",
        "guest_pre_survey",
    ]:
        return (
            TempUserIdType.next_committee,
            inquiry_info["next_committee_id"],
            InquiryInfo(**inquiry_info),
            inquiry_info["next_committee"]["name"],
        )

    if login_hint in ["committee_recommender", "authority_committee_recommender"]:
        inquiries = inquiry_info["committee_inquiry"]
        if inquiries["authority_id"]:
            return (
                TempUserIdType.authority,
                inquiries["authority_id"],
                InquiryInfo(**inquiry_info),
                inquiries["authority"]["authority_name"],
            )
        if inquiries["pre_committee_id"]:
            return (
                TempUserIdType.next_committee,
                inquiries["pre_committee_id"],
                InquiryInfo(**inquiry_info),
                inquiries["next_committee"]["name"],
            )

    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="無效的存取碼")


async def get_otp_temp_auth_session(
    login_hint: str, id: UUID, page: str
) -> AcceptOAuth2ConsentRequestSession:
    """取得 jwt claims"""
    role, role_id = (
        LOGIN_HINT_DICT[login_hint].role,
        LOGIN_HINT_DICT[login_hint].role_id,
    )
    id_type, user_id, inquiry_info, nickname = await get_otp_user_info(id, login_hint)
    session = {
        "id": str(user_id),
        "nickname": nickname,
        "page": page,
        "login_hint": login_hint,
        "inquiry_info": inquiry_info.dict(),
        "id_type": id_type,
    }
    inquiry_id = None
    if inquiry_info.recommender_committee_inquiries_id:
        inquiry_id = inquiry_info.recommender_committee_inquiries_id
    if inquiry_info.recommender_observer_inquiries_id:
        inquiry_id = inquiry_info.recommender_observer_inquiries_id
    # TODO get role perm by role_id
    session["https://hasura.io/jwt/claims"] = {
        "x-hasura-allowed-roles": [role],
        "x-hasura-default-role": role,
        "x-hasura-user-id": str(user_id),
        "x-hasura-username": str(user_id),
        "x-hasura-allow-user-ids": str(
            {
                id,
            }
        ).replace(
            "'", ""
        ),  # NOTE: this for test hasura valiator
    }
    if inquiry_id:
        session["https://hasura.io/jwt/claims"].update(
            {"x-hasura-inquiry-id": inquiry_id}
        )
    return AcceptOAuth2ConsentRequestSession(access_token=session, id_token=session)


async def get_dongle_temp_auth_session(
    login_hint: str, id: UUID, page: str, user: dict
) -> AcceptOAuth2ConsentRequestSession:
    """取得 jwt claims"""
    role, id_type = (
        LOGIN_HINT_DONGLE_DICT[login_hint].role,
        LOGIN_HINT_DONGLE_DICT[login_hint].id_type,
    )
    session = {
        "id": str(id),
        "nickname": login_hint,
        "page": page,
        "login_hint": login_hint,
        "id_type": id_type,
    }

    session["https://hasura.io/jwt/claims"] = {
        "x-hasura-allowed-roles": [role],
        "x-hasura-default-role": role,
        "x-hasura-user-id": str(id),
        "x-hasura-username": str(id),
        "x-hasura-audit-session-id": str(user["audit_session_id"]),
        "x-hasura-allow-user-ids": str(
            {
                id,
            }
        ).replace(
            "'", ""
        ),  # NOTE: this for test hasura valiator
    }
    return AcceptOAuth2ConsentRequestSession(access_token=session, id_token=session)


async def get_scopes(scopes: list[str]) -> list[ScopeSchema]:
    """取得 scope 對應資料"""
    list_ = []
    for i in scopes:
        if i in SCOPE_MAP:
            list_.append(ScopeSchema(name=i, is_show=True, description=SCOPE_MAP[i]))
            continue
        list_.append(ScopeSchema(name=i))
    return list_


def is_password_verify(password: str) -> bool:
    """驗證密碼強度 密碼規則須符合規則中任三種: 至少8個字元、包含數字、包含大寫字元、包含小寫字元、包含特殊字元"""
    # at least 3 patten
    match_patten_num = 0
    upper_pattern = re.compile(r"(?=.*[A-Z])")
    upper_result = upper_pattern.findall(password)
    if upper_result:
        match_patten_num += 1

    lower_pattern = re.compile(r"(?=.*[a-z])")
    lower_result = lower_pattern.findall(password)
    if lower_result:
        match_patten_num += 1

    digital_pattern = re.compile(r"(?=.*\d)")
    digital_result = digital_pattern.findall(password)
    if digital_result:
        match_patten_num += 1

    symbol_pattern = re.compile(r"(?=.*[\W])")
    symbol_result = symbol_pattern.findall(password)
    if symbol_result:
        match_patten_num += 1

    if match_patten_num >= 3:
        return True
    return False
