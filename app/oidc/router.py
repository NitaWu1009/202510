import json
import logging
import re
from typing import List

from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi_csrf_protect import CsrfProtect
from ory_hydra_client import ApiException
from ory_hydra_client.model.string_slice_json_format import StringSliceJSONFormat
from ory_hydra_client.models import AcceptOAuth2ConsentRequest

from app.authorities.resources import check_authority_exists
from app.captcha.resources import verify_captcha
from app.core.config import HYDRA_FAILED_REDIRECT_URL, TEMPLATES
from app.helper.auth import verify_hasura_token
from app.helper.graphql.client import get_gql_client
from app.helper.hasura import HasuraException
from app.helper.utlis import is_valid_email, is_valid_phone
from app.oidc.auth import check_user_perm, verify_token
from app.system_logs.resources import LogCode, insert_logs_to_db
from app.user.resources import reset_pwd
from app.user.schema import PWD_DUPLICATED_LIMIT

from .depend import get_hydra_client
from .resources import (
    auth_user,
    create_user,
    get_auth_session,
    get_dongle_temp_auth_session,
    get_hashed_password,
    get_login_hint,
    get_otp_temp_auth_session,
    get_scopes,
    get_user_by_id,
    is_password_match,
    is_password_verify,
    is_username_exist,
    sso_auth_user,
    verify_observer_access_code,
    verify_user_by_dongle_verification_code,
)
from .rsa.rsa import decrypt_password, load_public_key
from .schema import (
    LOGIN_HINT_DICT,
    LOGIN_HINT_DONGLE_DICT,
    ChangePasswordArgsReq,
    CreateUserSchema,
    Detail,
    HasuraResetUserPasswordReq,
    RefreshResp,
    RefreshSchema,
    UserId,
)

router = APIRouter()
security = HTTPBearer()


@router.post(
    "/register",
    name="user:register",
    response_model=UserId,
)
async def register_user(
    user_schema: CreateUserSchema,
    _: dict = Depends(verify_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> UserId:
    """註冊"""
    # check perm
    user = await check_user_perm(["user-management-all-all"], credentials)
    await check_authority_exists(user_schema.authority_id)

    # 驗證信箱格式
    if not is_valid_email(user_schema.username):
        logging.error(f"Invalid email format: {user_schema.username}")
        raise HasuraException(
            status_code=400,
            message="帳號需符合 Email 格式",
        )
    # 驗證電話格式
    if user_schema.phone_number and not is_valid_phone(user_schema.phone_number):
        logging.error(f"Invalid phone format: {user_schema.phone_number}")
        raise HasuraException(
            status_code=400,
            message="電話格式需符合 09xxxxxxxx 或 02-12345678 格式",
        )

    if await is_username_exist(user_schema.username):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="帳號已存在")

    if not is_password_verify(user_schema.password.get_secret_value()):
        raise HasuraException(
            status_code=400,
            message="密碼規則須符合規則中任三種: 至少8個字元、包含數字、包含大寫字元、包含小寫字元、包含特殊字元",
        )

    user_id = await create_user(
        user_schema.username,
        user_schema.username,
        user_schema.nickname,
        user_schema.password.get_secret_value(),
        user_schema.authority_id,
        user_schema.phone_number,
    )
    await insert_logs_to_db(
        user_id=user.id,
        user_name=user.username,
        log_code=LogCode.USER_REGISTER,
        data={
            "username": user_schema.username,
            "nickname": user_schema.nickname,
            "authority_id": user_schema.authority_id,
            "phone_number": user_schema.phone_number,
            "user_id": user_id,
        },
    )
    return UserId(user_id=user_id)


@router.get("/login", name="user:login_info", response_class=HTMLResponse)
async def login_user_info(
    login_challenge: str,
    request: Request,
    csrf_protect: CsrfProtect = Depends(),
) -> HTMLResponse:
    """確認用戶是否在登入狀態"""
    try:
        hydra_client = get_hydra_client()
        req = hydra_client.get_o_auth2_login_request(login_challenge)
        acr_values = []
        try:
            acr_values = req.oidc_context.acr_values
        except:
            pass
    except ApiException as e:
        resp = json.loads(e.body)
        redirect_to = resp.get("redirect_to", HYDRA_FAILED_REDIRECT_URL)
        return RedirectResponse(redirect_to)

    # 自動登入流程（例如 SSO）
    if req.skip:
        resp = hydra_client.accept_o_auth2_login_request(
            login_challenge,
            accept_o_auth2_login_request={
                "subject": req.subject,
            },
        )
        return RedirectResponse(resp.redirect_to)

    # 判斷登入方式
    login_type, login_hint, page, code = get_login_hint(acr_values)

    base_url = str(request.base_url)
    if not base_url.startswith("https://"):
        base_url = base_url.replace("http://", "https://")
    # 根據 login_type 決定回傳樣板
    if login_type == "otp":
        return TEMPLATES.TemplateResponse(
            "oidc/login_otp.html",
            {
                "request": request,
                "login_hint": login_hint,
                "page": page,
                "csrf_token": csrf_protect.generate_csrf(),
                "challenge": login_challenge,
                "api_host": f"{base_url}auth",
            },
        )
    elif login_type == "dongle":
        return TEMPLATES.TemplateResponse(
            "oidc/login_dongle.html",
            {
                "request": request,
                "login_hint": login_hint,
                "page": page,
                "code": code,
                "csrf_token": csrf_protect.generate_csrf(),
                "challenge": login_challenge,
                "api_host": f"{base_url}auth",
            },
        )
    elif login_type == "sso":
        return TEMPLATES.TemplateResponse(
            "oidc/login_sso.html",
            {
                "request": request,
                "csrf_token": csrf_protect.generate_csrf(),
                "challenge": login_challenge,
                "api_host": f"{base_url}auth",
                "public_key": load_public_key(),
            },
        )

    else:  # default: "basic"
        return TEMPLATES.TemplateResponse(
            "oidc/login_basic.html",
            {
                "request": request,
                "csrf_token": csrf_protect.generate_csrf(),
                "challenge": login_challenge,
                "api_host": f"{base_url}auth",
                "public_key": load_public_key(),
            },
        )


@router.post("/login", name="user:login", response_class=RedirectResponse)
async def login_user(
    request: Request,
    challenge: str = Form(),
    username: str = Form(),
    encrypted_password: str = Form(),
    captcha_id: str = Form(),
    captcha_code: str = Form(),
    csrf_token: str = Form(),
    remember: bool = Form(False),
    csrf_protect: CsrfProtect = Depends(),
) -> RedirectResponse:
    """登入用戶"""

    csrf_protect.validate_csrf(csrf_token)
    # 驗證 Captcha
    is_pass_captcha = await verify_captcha(captcha_id, captcha_code)
    if not is_pass_captcha:
        base_url = str(request.base_url)
        if not "https" in base_url:
            base_url = base_url.replace("http://", "https://")

        await insert_logs_to_db(
            user_name="一般登入",
            log_code=LogCode.LOGIN_FAIL,
            data={"username": username},
            extra_text="驗證碼輸入錯誤",
        )
        return TEMPLATES.TemplateResponse(
            "oidc/login_basic.html",
            {
                "request": request,
                "csrf_token": csrf_protect.generate_csrf(),
                "challenge": challenge,
                "api_host": f"{base_url}auth",
                "public_key": load_public_key(),
                "error": "驗證碼輸入錯誤",
            },
        )
    password = decrypt_password(encrypted_password)
    try:
        user = await auth_user(username, password)
    except HTTPException as e:
        base_url = str(request.base_url)
        if not "https" in base_url:
            base_url = base_url.replace("http://", "https://")
        return TEMPLATES.TemplateResponse(
            "oidc/login_basic.html",
            {
                "request": request,
                "csrf_token": csrf_protect.generate_csrf(),
                "challenge": challenge,
                "api_host": f"{base_url}auth",
                "public_key": load_public_key(),
                "error": e.detail,
            },
        )

    acr_values = []
    try:
        acr_values = request.oidc_context.acr_values
    except:
        pass
    _, __, page, ___ = get_login_hint(acr_values)
    async with get_gql_client() as c:
        await c.execute("app/oidc/gql/update_login_at.gql", {"id": user.id})
    hydra_client = get_hydra_client()
    resp = hydra_client.accept_o_auth2_login_request(
        challenge,
        accept_o_auth2_login_request={
            "subject": user.id,
            "remember": remember,
            "remember_for": 3600,
            "context": {
                "login_method": "default",
                "login_source": "default",
                "page": "default",
            },
            "acr": f"default:{page}",
        },
    )
    return RedirectResponse(resp.redirect_to)


@router.post("/sso/login", name="user:login", response_class=RedirectResponse)
async def login_sso_user(
    request: Request,
    challenge: str = Form(),
    username: str = Form(),
    encrypted_password: str = Form(),
    captcha_id: str = Form(),
    captcha_code: str = Form(),
    csrf_token: str = Form(),
    remember: bool = Form(False),
    csrf_protect: CsrfProtect = Depends(),
) -> RedirectResponse:
    """登入SSO用戶"""
    csrf_protect.validate_csrf(csrf_token)
    # 驗證 Captcha
    is_pass_captcha = await verify_captcha(captcha_id, captcha_code)
    if not is_pass_captcha:
        base_url = str(request.base_url)
        if not "https" in base_url:
            base_url = base_url.replace("http://", "https://")

        await insert_logs_to_db(
            user_name="SSO 登入",
            log_code=LogCode.SSO_LOGIN_FAIL,
            data={"username": username},
            extra_text="驗證碼輸入錯誤",
        )
        return TEMPLATES.TemplateResponse(
            "oidc/login_basic.html",
            {
                "request": request,
                "csrf_token": csrf_protect.generate_csrf(),
                "challenge": challenge,
                "api_host": f"{base_url}auth",
                "public_key": load_public_key(),
                "error": "驗證碼輸入錯誤",
            },
        )
    password = decrypt_password(encrypted_password)
    try:
        user = await sso_auth_user(username, password)
    except HTTPException as e:
        base_url = str(request.base_url)
        if not "https" in base_url:
            base_url = base_url.replace("http://", "https://")
        return TEMPLATES.TemplateResponse(
            "oidc/login_basic.html",
            {
                "request": request,
                "csrf_token": csrf_protect.generate_csrf(),
                "challenge": challenge,
                "api_host": f"{base_url}auth",
                "public_key": load_public_key(),
                "error": e.detail,
            },
        )

    acr_values = []
    try:
        acr_values = request.oidc_context.acr_values
    except:
        pass
    _, login_hint, page, __ = get_login_hint(acr_values)

    async with get_gql_client() as c:
        await c.execute("app/oidc/gql/update_login_at.gql", {"id": user.id})
    hydra_client = get_hydra_client()
    resp = hydra_client.accept_o_auth2_login_request(
        challenge,
        accept_o_auth2_login_request={
            "subject": user.id,
            "remember": remember,
            "remember_for": 3600,
            "context": {
                "login_method": "sso",
                "login_source": login_hint,
                "page": page,
            },
            "acr": f"sso:{page}",
        },
    )
    return RedirectResponse(resp.redirect_to)


@router.post("/otp/login", name="user:verify-otp", response_class=RedirectResponse)
async def login_otp(
    request: Request,
    challenge: str = Form(...),
    otp_code: str = Form(...),
    csrf_token: str = Form(...),
    login_hint: str | None = Form("default"),
    page: str | None = Form("default"),
    csrf_protect: CsrfProtect = Depends(),
) -> RedirectResponse:
    """驗證 OTP 登入"""
    csrf_protect.validate_csrf(csrf_token)

    try:
        # 檢查 OTP（此函數須返回對應使用者資料，例如 ID）
        if login_hint in LOGIN_HINT_DICT.keys():
            code_entry = await verify_observer_access_code(otp_code)
            await insert_logs_to_db(
                user_id=code_entry["id"],
                user_name="OTP 使用者",
                log_code=LogCode.OTP_LOGIN_SUCC,
                access_code_id=code_entry["id"],
                user_role=login_hint,
                data={"otp_code": otp_code, "login_hint": login_hint, "page": page},
            )
        else:
            base_url = str(request.base_url)
            await insert_logs_to_db(
                user_name="OTP 使用者",
                log_code=LogCode.OTP_LOGIN_FAIL,
                user_role=login_hint,
                data={"otp_code": otp_code, "login_hint": login_hint, "page": page},
            )
            if not "https" in base_url:
                base_url = base_url.replace("http://", "https://")
            return TEMPLATES.TemplateResponse(
                "oidc/login_otp.html",
                {
                    "request": request,
                    "csrf_token": csrf_protect.generate_csrf(),
                    "challenge": challenge,
                    "api_host": f"{base_url}auth",
                    "login_hint": login_hint,
                    "page": page,
                    "error": "驗證類型有誤",
                },
            )
    except HTTPException as e:
        await insert_logs_to_db(
            user_name="OTP 使用者",
            log_code=LogCode.OTP_LOGIN_FAIL,
            user_role=login_hint,
            data={"otp_code": otp_code, "login_hint": login_hint, "page": page},
        )
        # 回傳 OTP 頁面並顯示錯誤訊息
        base_url = str(request.base_url)
        if not "https" in base_url:
            base_url = base_url.replace("http://", "https://")
        return TEMPLATES.TemplateResponse(
            "oidc/login_otp.html",
            {
                "request": request,
                "csrf_token": csrf_protect.generate_csrf(),
                "challenge": challenge,
                "api_host": f"{base_url}auth",
                "error": e.detail,
                "login_hint": login_hint,
                "page": page,
            },
        )
    except Exception as e:

        await insert_logs_to_db(
            user_name="OTP 使用者",
            log_code=LogCode.OTP_LOGIN_FAIL,
            user_role=login_hint,
            data={"otp_code": otp_code, "login_hint": login_hint, "page": page},
        )
        logging.error(f"驗證 OTP 發生未預期錯誤: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="驗證碼處理失敗，請稍後再試",
        )

    # 接受 Hydra 的 login
    hydra_client = get_hydra_client()
    resp = hydra_client.accept_o_auth2_login_request(
        challenge,
        accept_o_auth2_login_request={
            "subject": code_entry["id"],
            "remember": True,
            "remember_for": 3600,
            "context": {"login_method": "otp", "login_source": login_hint},
            "acr": f"otp:{login_hint}:{page}",
        },
    )
    return RedirectResponse(resp.redirect_to)


@router.post(
    "/dongle/login", name="user: verify-dongle", response_class=RedirectResponse
)
async def login_dongle(
    request: Request,
    challenge: str = Form(...),
    email: str = Form(...),
    code: str = Form(...),
    csrf_token: str = Form(...),
    login_hint: str | None = Form("default"),
    page: str | None = Form("default"),
    csrf_protect: CsrfProtect = Depends(),
) -> RedirectResponse:
    """驗證 DONGLE 登入"""
    csrf_protect.validate_csrf(csrf_token)

    try:
        # 檢查 DONGLE（此函數須返回對應使用者資料，例如 ID）
        if login_hint in [
            "committee_onsite_audit",
            "observer_onsite_audit",
            "guest_onsite_audit",
        ]:
            async with get_gql_client() as c:
                resp = await c.execute(
                    "app/oidc/gql/get_verification_code.gql", {"code": code}
                )
                dongle_verification_codes = resp["dongle_verification_code"]
            print(f"{dongle_verification_codes=}")
            if not dongle_verification_codes:
                base_url = str(request.base_url)
                return TEMPLATES.TemplateResponse(
                    "oidc/login_dongle.html",
                    {
                        "request": request,
                        "csrf_token": csrf_protect.generate_csrf(),
                        "challenge": challenge,
                        "api_host": f"{base_url}auth",
                        "error": "驗證碼無效",
                        "login_hint": login_hint,
                        "page": page,
                        "code": code,
                    },
                )
            user = verify_user_by_dongle_verification_code(
                dongle_verification_codes[0], login_hint, email=email
            )

            await insert_logs_to_db(
                user_id=user["id"],
                user_name=user["email"],
                log_code=LogCode.DONGLE_LOGIN_SUCC,
                data={
                    "code": code,
                    "login_hint": login_hint,
                    "page": page,
                    "dongle_verification_code": dongle_verification_codes[0],
                },
            )
        else:
            base_url = str(request.base_url)
            if not "https" in base_url:
                base_url = base_url.replace("http://", "https://")
            await insert_logs_to_db(
                user_name="Dongle登入",
                log_code=LogCode.DONGLE_LOGIN_FAIL,
                data={
                    "code": code,
                    "login_hint": login_hint,
                    "page": page,
                },
                extra_text="驗證類型有誤",
            )
            return TEMPLATES.TemplateResponse(
                "oidc/login_dongle.html",
                {
                    "request": request,
                    "csrf_token": csrf_protect.generate_csrf(),
                    "challenge": challenge,
                    "api_host": f"{base_url}auth",
                    "error": "驗證類型有誤",
                    "login_hint": login_hint,
                    "page": page,
                    "code": code,
                },
            )
    except HTTPException as e:
        # 回傳 OTP 頁面並顯示錯誤訊息
        base_url = str(request.base_url)
        if not "https" in base_url:
            base_url = base_url.replace("http://", "https://")
        await insert_logs_to_db(
            user_name="Dongle登入",
            log_code=LogCode.DONGLE_LOGIN_FAIL,
            data={
                "code": code,
                "login_hint": login_hint,
                "page": page,
            },
            extra_text=e.detail,
        )
        return TEMPLATES.TemplateResponse(
            "oidc/login_dongle.html",
            {
                "request": request,
                "csrf_token": csrf_protect.generate_csrf(),
                "challenge": challenge,
                "api_host": f"{base_url}auth",
                "error": e.detail,
                "login_hint": login_hint,
                "page": page,
                "code": code,
            },
        )
    except Exception as e:
        await insert_logs_to_db(
            user_name="Dongle登入",
            log_code=LogCode.DONGLE_LOGIN_FAIL,
            data={
                "code": code,
                "login_hint": login_hint,
                "page": page,
            },
            extra_text=f"驗證 DONGLE 發生未預期錯誤: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="驗證碼處理失敗，請稍後再試",
        )

    # 接受 Hydra 的 login
    hydra_client = get_hydra_client()
    resp = hydra_client.accept_o_auth2_login_request(
        challenge,
        accept_o_auth2_login_request={
            "subject": user["id"],
            "remember": True,
            "remember_for": 3600,
            "context": {"login_method": "dongle", "login_source": login_hint},
            "acr": f"dongle:{login_hint}:{page}:{code}",
        },
    )
    return RedirectResponse(resp.redirect_to)


@router.get("/consent", name="user:consent_info", response_class=HTMLResponse)
async def consent_user_info(
    consent_challenge: str,
    request: Request,
    csrf_protect: CsrfProtect = Depends(),
) -> HTMLResponse:
    """確認用戶授權資料"""

    try:
        hydra_client = get_hydra_client()
        req = hydra_client.get_o_auth2_consent_request(consent_challenge)
    except ApiException as e:
        resp = json.loads(e.body)
        redirect_to = resp.get("redirect_to", HYDRA_FAILED_REDIRECT_URL)
        return RedirectResponse(redirect_to)

    acr_values = []
    try:
        acr_values = req.oidc_context.acr_values
    except:
        pass
    login_type, login_hint, page, code = get_login_hint(acr_values)

    print(f"{login_type=}")
    print(f"{login_hint=}")
    print(f"{page=}")
    print(f"{code=}")
    print(f"{req.subject=}")
    if login_type == "otp":
        session = await get_otp_temp_auth_session(login_hint, req.subject, page)
    elif login_type == "dongle":
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/oidc/gql/get_verification_code.gql", {"code": code}
            )
            dongle_verification_codes = resp["dongle_verification_code"]
        user = verify_user_by_dongle_verification_code(
            dongle_verification_codes[0], login_hint, id=req.subject
        )
        if not login_hint in LOGIN_HINT_DONGLE_DICT.keys():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="無效的授權資訊"
            )
        session = await get_dongle_temp_auth_session(
            login_hint, req.subject, page, user
        )
    elif login_type == "default":
        user = await get_user_by_id(req.subject)
        session = await get_auth_session(
            user, scope=req.requested_scope, login_hint=login_hint, page=page
        )
    if req.skip:
        resp = hydra_client.accept_o_auth2_consent_request(
            consent_challenge,
            accept_o_auth2_consent_request={
                "grant_scope": req.requested_scope,
                "grant_access_token_audience": req.requested_access_token_audience,
                "session": session,
            },
        )
        return RedirectResponse(resp.redirect_to)

    base_url = str(request.base_url)
    if not "https" in base_url:
        base_url = base_url.replace("http://", "https://")
    return TEMPLATES.TemplateResponse(
        "oidc/consent.html",
        {
            "request": request,
            "csrf_token": csrf_protect.generate_csrf(),
            "challenge": consent_challenge,
            "api_host": f"{base_url}auth",
            "scopes": await get_scopes(req.client.scope.split(" ")),
            "nickname": "",
            "login_type": login_type,
            "login_hint": login_hint,
            "page": page,
            "code": code,
        },
    )


@router.post("/consent", name="user:consent", response_class=RedirectResponse)
async def consent_user(
    challenge: str = Form(),
    grant_scope: List[str] = Form(),
    accept: bool = Form(),
    remember: bool = Form(False),
    login_hint: str | None = Form("default"),
    login_type: str | None = Form("default"),
    page: str | None = Form("default"),
    code: str | None = Form("default"),
    csrf_token: str = Form(),
    csrf_protect: CsrfProtect = Depends(),
) -> RedirectResponse:
    """授權用戶"""
    csrf_protect.validate_csrf(csrf_token)

    hydra_client = get_hydra_client()
    if not accept:
        resp = hydra_client.reject_o_auth2_consent_request(
            challenge,
            reject_o_auth2_request={
                "error": "access_denied",
                "error_description": "denied by owner",
            },
        )
        return RedirectResponse(resp.redirect_to)

    req = hydra_client.get_o_auth2_consent_request(challenge)

    if login_type == "otp":
        if not login_hint in LOGIN_HINT_DICT.keys():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="無效的授權資訊"
            )
        session = await get_otp_temp_auth_session(login_hint, req.subject, page)
    elif login_type == "dongle":
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/oidc/gql/get_verification_code.gql", {"code": code}
            )
            dongle_verification_codes = resp["dongle_verification_code"]
        user = verify_user_by_dongle_verification_code(
            dongle_verification_codes[0], login_hint, id=req.subject
        )
        if not login_hint in LOGIN_HINT_DONGLE_DICT.keys():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="無效的授權資訊"
            )
        session = await get_dongle_temp_auth_session(
            login_hint, req.subject, page, user
        )
    elif login_type == "sso":
        user = await get_user_by_id(req.subject)
        session = await get_auth_session(
            user, scope=grant_scope, login_hint=login_hint, page=page
        )
    else:
        user = await get_user_by_id(req.subject)
        session = await get_auth_session(
            user, scope=grant_scope, login_hint=login_hint, page=page
        )
    resp = hydra_client.accept_o_auth2_consent_request(
        challenge,
        accept_o_auth2_consent_request=AcceptOAuth2ConsentRequest(
            grant_scope=StringSliceJSONFormat(grant_scope),
            session=session,
            remember=remember,
            remember_for=3600,
        ),
    )
    return RedirectResponse(resp.redirect_to, status_code=303)


@router.get("/logout", name="user:login_info", response_class=HTMLResponse)
async def logout_user_info(logout_challenge: str, request: Request) -> HTMLResponse:
    """確認用戶是否在登入狀態"""
    print(f"{request=}")
    try:
        hydra_client = get_hydra_client()
        hydra_client.get_o_auth2_logout_request(logout_challenge)
    except ApiException as e:
        resp = json.loads(e.body)
        redirect_to = resp.get("redirect_to", HYDRA_FAILED_REDIRECT_URL)
        return RedirectResponse(redirect_to)

    # await insert_logs_to_db(
    #     code_entry["id"],
    #     "OTP 使用者",
    #     LogCode.LOGIN_FAIL,
    #     access_code_id=code_entry["id"],
    #     user_role=login_hint,
    # )
    resp = hydra_client.accept_o_auth2_logout_request(logout_challenge)
    return RedirectResponse(resp.redirect_to)


@router.post("/refresh", name="user:refresh", response_model=RefreshResp)
async def refresh_token(
    refresh_schema: RefreshSchema,
) -> RefreshResp:
    """更新 Token"""
    acr_value = refresh_schema.session.id_token.id_token_claims.acr
    login_type, login_hint, page, code = get_login_hint([acr_value])
    if login_type == "default":
        user = await get_user_by_id(refresh_schema.subject)
        session = await get_auth_session(
            user, scope=refresh_schema.granted_scopes, login_hint=login_hint, page=page
        )
    elif login_type == "otp":
        session = await get_otp_temp_auth_session(
            login_hint=login_hint,
            id=refresh_schema.subject,
            page=page,
        )
    elif login_type == "dongle":
        async with get_gql_client() as c:
            resp = await c.execute(
                "app/oidc/gql/get_verification_code.gql", {"code": code}
            )
            dongle_verification_codes = resp["dongle_verification_code"]
        user = verify_user_by_dongle_verification_code(
            dongle_verification_codes[0], login_hint, id=refresh_schema.subject
        )
        if not login_hint in LOGIN_HINT_DONGLE_DICT.keys():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="無效的授權資訊"
            )
        session = await get_dongle_temp_auth_session(
            login_hint=login_hint, id=refresh_schema.subject, page=page, user=user
        )

    return RefreshResp(session=session.to_dict())


@router.post("/change_password", response_model=Detail)
async def change_password(
    req: ChangePasswordArgsReq,
    _: dict = Depends(verify_hasura_token),
) -> Detail:
    """修改密碼: 使用者自行修改密碼"""

    async with get_gql_client() as c:
        result = await c.execute(
            "app/oidc/gql/get_pwd_by_id.gql", {"id": req.session_variables.user_id}
        )
        if not result:
            raise HasuraException(status_code=400, message="取得使用者失敗")

        if not (
            await is_password_match(
                req.input.old_pwd.get_secret_value(),
                result["user_by_pk"]["hashed_password"],
            )
        ):
            raise HasuraException(status_code=400, message="舊密碼不符")

    new_password = req.input.new_pwd.get_secret_value()
    if not is_password_verify(new_password):
        raise HasuraException(
            status_code=400,
            message="密碼規則須符合規則中任三種: 至少8個字元、包含數字、包含大寫字元、包含小寫字元、包含特殊字元",
        )

    for password in result["user_by_pk"]["recent_password"]:
        if await is_password_match(new_password, password):
            raise HasuraException(
                status_code=400, message=f"新密碼須與前{PWD_DUPLICATED_LIMIT}次不相同!"
            )

    user = await reset_pwd(
        req.session_variables.user_id,
        await get_hashed_password(new_password),
        result["user_by_pk"]["recent_password"],
    )
    # TODO log and fix revoke_o_auth2_login_sessions
    # update pwd of XX (req.input.user_id) by req.session_variables.user_id
    # hydra_client = get_hydra_client()
    # hydra_client.revoke_o_auth2_login_sessions(req.session_variables.user_id)

    return Detail(detail="變更成功，請重新登入")


@router.post("/reset_password", name="user:reset_password")
async def hasura_reset_user_password(
    req: HasuraResetUserPasswordReq,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Detail:
    """重設使用者密碼: 需要有權限管理權限"""

    # check perm
    await check_user_perm(["user-management-all-all"], credentials)

    updated_user_id = req.session_variables.user_id
    async with get_gql_client() as c:
        result = await c.execute(
            "app/oidc/gql/get_user_by_id.gql", {"id": updated_user_id}
        )
        if not result:
            raise HasuraException(status_code=400, message="取得操作使用者失敗")

    new_password = req.input.password.get_secret_value()
    if not is_password_verify(new_password):
        raise HasuraException(
            status_code=400,
            message="密碼規則須符合規則中任三種: 至少8個字元、包含數字、包含大寫字元、包含小寫字元、包含特殊字元",
        )

    async with get_gql_client() as c:
        result = await c.execute(
            "app/oidc/gql/get_pwd_by_id.gql",
            {"id": req.input.user_id},
        )
        if not result["user_by_pk"]:
            raise HasuraException(status_code=400, message="查無此使用者")

    for password in result["user_by_pk"]["recent_password"]:
        if await is_password_match(new_password, password):
            raise HasuraException(
                status_code=400, message=f"新密碼須與前{PWD_DUPLICATED_LIMIT}次不相同!"
            )

    user = await reset_pwd(
        req.input.user_id,
        await get_hashed_password(new_password),
        result["user_by_pk"]["recent_password"],
    )
    # TODO log
    # update pwd of XX (req.input.user_id) by updated_user_id
    return Detail(detail="重設成功")


@router.get("/validate/hasura")
async def validate_hasura(
    request: Request,
):
    """正式環境中在 Caddy 使用此 API 來對 hasura schema 進行阻擋"""
    body = request.headers.get("x-original-body", "")
    if re.search(r"(__schema|__type|__typename)", body, re.IGNORECASE):
        logging.info(f"403 Request body: {body}")
        raise HTTPException(
            status_code=403, detail="Introspection queries are not allowed"
        )
    return Response(status_code=200)
