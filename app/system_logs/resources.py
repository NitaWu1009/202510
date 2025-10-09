from uuid import UUID

from loguru import logger

from app.helper.graphql.client import get_gql_client

from .schema import LOG_DICT, LogCode


async def insert_logs_to_db(
    user_name: str,
    log_code: LogCode,
    user_id: UUID | None = None,
    access_code_id: UUID | None = None,
    user_role: str | None = None,
    data: dict | None = None,
    extra_text: str | None = None,
):
    log_info = LOG_DICT[log_code]

    if log_code in [
        LogCode.DONGLE_LOGIN_FAIL,
        LogCode.LOGIN_FAIL,
        LogCode.PRE_AUDIT_NOTIFICATION_GET_FILLING_DATA_FAIL,
    ]:
        logger.bind(action_type="SYSTEM LOG").error(
            f"{log_info.name}-{log_info.content}({log_info.code})"
        )
    else:
        logger.bind(action_type="SYSTEM LOG").info(
            f"{log_info.name}-{log_info.content}({log_info.code})"
        )
    async with get_gql_client() as c:
        await c.execute(
            "app/system_logs/gql/insert_log.gql",
            {
                "name": log_info.name,
                "content": log_info.content,
                "code": log_info.code,
                "user_id": user_id,
                "user_name": user_name,
                "access_code_id": access_code_id,
                "user_role": user_role,
                "data": data,
                "extra_text": extra_text,
            },
        )
