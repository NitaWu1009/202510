import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.helper.auth import verify_hasura_token
from app.helper.graphql.client import get_gql_client
from app.oidc.auth import check_user_perm
from app.system_logs.resources import insert_logs_to_db
from app.system_logs.schema import LogCode

from .schema import (
    EditCyberAttackDefenseExerciseResponse,
    GetCyberAttackDefenseExerciseInput,
    GetCyberAttackDefenseExerciseResponse,
    HasuraEditCyberAttackDefenseExerciseInput,
    HasuraGetCyberAttackDefenseExerciseInput,
    PostEditCyberAttackDefenseExerciseInput,
)
from .services.cyber_attack_defense_exercise import (
    edit_exercise_with_children,
    get_exercise_with_children,
)

router = APIRouter()
security = HTTPBearer()

logger = logging.getLogger(__name__)


@router.get(
    "",
    name="cyber attack defense exercise:get cyber attack defense exercise",
    response_model=GetCyberAttackDefenseExerciseResponse,
    status_code=status.HTTP_200_OK,
)
async def get_cyber_attack_defense_exercise(
    req: HasuraGetCyberAttackDefenseExerciseInput,
    _: dict = Depends(verify_hasura_token),
) -> GetCyberAttackDefenseExerciseResponse:
    """取得網路攻擊防禦演練各項資料。
    - _: 驗證 Hasura Token
    - return: 取得成功的回應資料
    - raise HTTPException: 如果驗證失敗或資料不正確，則拋出 HTTP 例外
    """
    try:
        input_data = GetCyberAttackDefenseExerciseInput.model_validate(req.input)
        async with get_gql_client() as client:
            response = await get_exercise_with_children(input_data, client)

            return GetCyberAttackDefenseExerciseResponse(
                system_msg_code=status.HTTP_200_OK, system_msg="取得成功", data=response
            )
    except Exception as e:
        logger.error(f"取得網路攻擊防禦演練失敗: {e}")
        raise HTTPException(status_code=500, detail="內部伺服器錯誤")


@router.post(
    "",
    name="cyber attack defense exercise:edit or save cyber attack defense exercise",
    response_model=EditCyberAttackDefenseExerciseResponse,
    status_code=status.HTTP_201_CREATED,
)
async def edit_cyber_attack_defense_exercise(
    req: HasuraEditCyberAttackDefenseExerciseInput,
    _: dict = Depends(verify_hasura_token),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> EditCyberAttackDefenseExerciseResponse:
    """編輯或儲存網路攻擊防禦演練各項資料。
    - req: 請求資料
    - _: 驗證 Hasura Token
    - return: 編輯成功的回應資料
    - raise HTTPException: 如果驗證失敗或資料不正確，則拋出 HTTP 例外
    """
    user = await check_user_perm(["cyber-attack-defense-exercise-all-all"], credentials)
    try:
        input_data = PostEditCyberAttackDefenseExerciseInput.model_validate(req.input)
        async with get_gql_client() as client:
            await edit_exercise_with_children(
                input_data, client, save_mode=req.input.is_saved
            )
        await insert_logs_to_db(
            user_id=user.id,
            user_name=user.username,
            log_code=LogCode.CYBER_ATTACK_EDIT,
            data={"username": user.username},
        )
        return EditCyberAttackDefenseExerciseResponse(
            system_msg_code=status.HTTP_204_NO_CONTENT,
            system_msg="編輯成功",
        )
    except Exception as e:
        logger.error(f"編輯網路攻擊防禦演練失敗: {e}")
        raise HTTPException(status_code=500, detail="內部伺服器錯誤")
