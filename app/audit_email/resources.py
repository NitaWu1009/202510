import logging
from urllib.parse import urljoin

from app.core.config import PAGE_HOST
from app.helper.graphql.client import get_gql_client

from .schema import (
    NDA_PRIVACY_CODES,
    MailCallbackUrl,
    MailTemplateDetail,
    MailType,
    NdaPrivacyType,
)


class AuditMailException(Exception):
    pass


async def get_mail_detail(year: int, mail_type: MailType):
    """取得信件相關資訊"""

    async with get_gql_client() as client:
        result = await client.execute(
            "app/audit_email/gql/get_mail_by_year_type.gql",
            {
                "year": year,
                "code": mail_type,
            },
        )
        mail_details = result["audit_email"]
    if not mail_details:
        logging.error(f"找不到對應的信件範本（信件類型 {mail_type}）")
        raise AuditMailException(f"找不到對應的信件範本（信件類型 {mail_type}）")
    return MailTemplateDetail(
        id=mail_details[0]["id"],
        topic=mail_details[0]["topic"],
        topic_params=mail_details[0]["topic_params"],
        content=mail_details[0]["content"],
        content_params=mail_details[0]["content_params"],
        year=mail_details[0]["doc_mgmt"]["year"],
        code=mail_details[0]["doc_mgmt"]["code"],
    )


def fill_callback_url(params: dict):
    """將符合 MailCallbackUrl 的 key 轉換為完整網址"""
    result = params.copy()
    for key in params:
        if key in MailCallbackUrl.__members__:
            result[key] = urljoin(PAGE_HOST, MailCallbackUrl[key].value)
    return result


async def get_nda_privacy_consent_paths(year: int, nda_privacy_type: NdaPrivacyType):
    """取得個資同意書、保密切結書資訊（路徑、檔名）"""
    async with get_gql_client() as client:
        result = await client.execute(
            "app/audit_email/gql/get_nda_privacy_path.gql",
            {
                "year": year,
                "codes": NDA_PRIVACY_CODES[nda_privacy_type],
            },
        )
        audit_document_mgmts = result["audit_document_mgmt"]
    file_info = []
    for audit_document_mgmt in audit_document_mgmts:
        for audit_document in audit_document_mgmt["audit_documents"]:
            if not audit_document["is_deleted"]:
                file_info.append(audit_document["fpath"])
                break
    return file_info
