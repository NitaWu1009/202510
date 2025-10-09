import copy
import json
import logging
import secrets
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import PAGE_HOST
from app.helper.graphql.client import get_gql_client
from app.helper.utlis import base64url_decode, generate_random_code, get_dt_now_with_tz
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .dongle.schema import (
    CredentialBase,
    CredentialIds,
    RegisterSessionCredentialReq,
    RegisterSessionCredentialResp,
    SuccessVerify,
)
from .dongle.setting import DONGLE_OPTION_DATA_TEMPLATE

# TODO remove print and remove testing origin
router = APIRouter()
security = HTTPBearer()


@router.get(
    "/challenge",
    name="dongel: get dongle challenge",
)
async def get_dongle_challenge(
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    # check perm
    await check_user_perm(["audit-session-management-all-all"], credentials)
    option = copy.deepcopy(DONGLE_OPTION_DATA_TEMPLATE)
    option["challenge"] = secrets.token_urlsafe(32)  # 產生新 challenge
    return JSONResponse(content=option)


@router.get(
    "/credentials",
    name="dongel: get dongle credentials",
)
async def get_dongle_credentials(
    request: Request,
):
    """取得當日場次的所有驗證資訊"""
    # check perm
    referer = request.headers.get("referer")
    print(f"{referer=}")
    if (
        PAGE_HOST not in referer
        and "https://fastapi--dev--acs-audit-platform-copy--meiliapmic.coder.ap-mic.com"
        not in referer
        and "http://localhost:9000" not in referer
    ):
        raise HTTPException(status_code=403, detail="Invalid origin")
    today = get_dt_now_with_tz()
    today = today.strftime("%Y-%m-%d")
    print(f"{today=}")
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/oidc/gql/get_today_credential.gql",
            {"today": today},
        )
        audit_sessions = resp["audit_sessions"]

    credentials, credential_ids = [], []

    for audit_session in audit_sessions:
        for credential_session in audit_session["dongle_credential_audit_sessions"]:
            dongle_credential = credential_session["dongle_credential"]
            credentials.append(dongle_credential["credential_id"])
            credential_ids.append(dongle_credential["id"])
    credentials = list(set(credentials))
    credential_ids = list(set(credential_ids))
    challenge = secrets.token_urlsafe(32)

    challenge_credentials = []
    for credential_id in credential_ids:
        expires_at = get_dt_now_with_tz() + timedelta(minutes=5)
        challenge_credentials.append(
            {
                "credential_id": credential_id,
                "challenge": challenge,
                "expires_at": expires_at,
                "type": "login",
            }
        )
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/oidc/gql/insert_challenge_credential.gql",
            {"objects": challenge_credentials},
        )
        audit_sessions = resp["insert_dongle_challenge"]

    option = copy.deepcopy(DONGLE_OPTION_DATA_TEMPLATE)
    option["challenge"] = challenge  # 產生新 challenge
    return CredentialIds(credential_ids=credentials, credential_info=option)


@router.post(
    "/credentials/register",
    name="dongel: register",
    response_model=RegisterSessionCredentialResp,
)
async def register_dongle_credentials(
    request: RegisterSessionCredentialReq,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> RegisterSessionCredentialResp:
    """將驗證資訊存入對應稽核場次"""
    # check perm
    user = await check_user_perm(["audit-session-management-all-all"], credentials)
    if not request.audit_session_ids:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_DINGLE_REGISTER,
            data={"audit_session_ids": request.audit_session_ids},
            extra_text=f"audit_session_ids must contain at least one UUID.",
        )
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"audit_session_ids must contain at least one UUID.",
        )
    # check credential_id exists?
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/oidc/gql/get_dongle_credential.gql",
            {"credential_id": request.credential.credential_id},
        )
        dongle_credentials = resp["dongle_credential"]
    if dongle_credentials:
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_DINGLE_REGISTER,
            data={"audit_session_ids": request.audit_session_ids},
            extra_text=f"'{request.credential.credential_id}' already exists.",
        )
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"'{request.credential.credential_id}' already exists.",
        )
    # get exists audit_session_ids
    query = {"is_deleted": {"_eq": False}, "id": {"_in": request.audit_session_ids}}
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/audit_sessions/gql/get_session_by_condition.gql", {"where": query}
        )
        audit_sessions = resp["audit_sessions"]
    if not audit_sessions:
        sessions_str = ", ".join([str(s_id) for s_id in request.audit_session_ids])
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.AUDIT_SESSION_DINGLE_REGISTER,
            data={"audit_session_ids": request.audit_session_ids},
            extra_text=f"sessions with id {sessions_str} not found.",
        )
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            f"sessions with id {sessions_str} not found.",
        )
    # generate credential data
    dongle_credential_id = uuid4()
    dongel_credential = {
        "credential_id": request.credential.credential_id,
        "credential_info": request.credential.credential_info,
        "id": dongle_credential_id,
    }
    credential_sessions, succ_sessions = [], []
    for audit_session in audit_sessions:
        credential_sessions.append(
            {
                "credential_id": dongle_credential_id,
                "audit_session_id": audit_session["id"],
            }
        )
        succ_sessions.append(UUID(audit_session["id"]))

    async with get_gql_client() as c:
        await c.execute(
            "app/oidc/gql/insert_dongle_credential.gql",
            {
                "dongle_credential": dongel_credential,
                "credential_audit_sessions": credential_sessions,
            },
        )

    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.AUDIT_SESSION_DINGLE_REGISTER,
        data={"audit_session_ids": request.audit_session_ids},
        extra_text="註冊驗證資訊成功",
    )
    return RegisterSessionCredentialResp(
        detail="註冊驗證資訊成功",
        succ_sessions=succ_sessions,
        failed_sessions=list(set(request.audit_session_ids) - set(succ_sessions)),
    )


@router.post(
    "/credentials/verify",
    name="dongel: verify",
)
async def verify_dongle_credential(
    request: CredentialBase,
):
    """將來源驗證資訊與資料庫驗證資訊做驗證"""
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/oidc/gql/get_dongle_credential.gql",
            {"credential_id": request.credential_id},
        )
        dongle_credentials = resp["dongle_credential"]
    print(f"{dongle_credentials=}")
    if not dongle_credentials:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            f"credential with credential_id {request.credential_id} not found.",
        )
    # check credential info
    db_dongle_challenges = dongle_credentials[0]["dongle_challenges"]
    if not db_dongle_challenges:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Challenge mismatch",
        )
    # get req credential info
    if not request.credential_info.get("clientDataJSON"):
        logging.error(f"get credential info failed. {request.credential_info=}")
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            f"get credential info failed. {request.credential_info=}",
        )

    req_data = base64url_decode(request.credential_info["clientDataJSON"])
    # 將 bytes 解成 JSON
    req_parsed = json.loads(req_data.decode())
    print(f"{req_parsed=}")
    # 取得 challenge 與 origin
    req_challenge = req_parsed["challenge"]
    req_origin = req_parsed["origin"]
    print(f"{req_challenge=}")
    is_pass, challenge = False, None
    print(f"{len(db_dongle_challenges)=}")

    for db_dongle_challenge in db_dongle_challenges:
        print(f"{db_dongle_challenge=}")
        print(f"{req_challenge=}")
        print(f"{db_dongle_challenge['challenge']=}")
        if db_dongle_challenge["is_used"] == True:
            continue
        expires_at = datetime.strptime(
            db_dongle_challenge["expires_at"], "%Y-%m-%dT%H:%M:%S.%f%z"
        )
        now = get_dt_now_with_tz()
        if now > expires_at:
            continue
        if req_challenge == db_dongle_challenge["challenge"]:
            is_pass = True
            challenge = db_dongle_challenge["challenge"]
            print(f"{db_dongle_challenge['challenge']=}")
            break
    if not is_pass:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Challenge mismatch",
        )
    print(f"{req_origin=}")
    if (
        PAGE_HOST not in req_origin
        and "https://fastapi--dev--acs-audit-platform-copy--meiliapmic.coder.ap-mic.com"
        not in req_origin
        and "http://localhost:9000" not in req_origin
    ):
        raise HTTPException(status_code=403, detail="Invalid origin")
    credential_id = dongle_credentials[0]["id"]
    expires_at = get_dt_now_with_tz() + timedelta(minutes=30)
    code = generate_random_code()
    async with get_gql_client() as c:
        resp = await c.execute(
            "app/oidc/gql/insert_dongle_verification_code.gql",
            {
                "object": {
                    "code": code,
                    "expires_at": expires_at,
                    "credential_id": credential_id,
                },
                "challenge": challenge,
            },
        )
        dongle_credentials = resp["insert_dongle_verification_code_one"]
    return SuccessVerify(code=code)
