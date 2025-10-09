import logging
from datetime import datetime, timezone

from fastapi import HTTPException

from app.cyber_attack_defense_exercise.schema import (
    AuthorityExcludedSystemInventoryForm,
    AuthorityProfile,
    AuthorityProfileAgencyFillInForm,
    AuthorityProfileAgencyIpv4Form,
    AuthorityProfileAgencyIpv6Form,
    AuthoritySystemInventory,
    ChiefContactPersonForm,
    ChiefContactSurveyForm,
    GetCyberAttackDefenseExerciseDataResponse,
    GetCyberAttackDefenseExerciseInput,
    PostEditCyberAttackDefenseExerciseInput,
    SocialEngineeringExcludedIPList,
    SocialEngineeringExcludedPublicIPForm,
)
from app.helper.graphql.client import GraphQLClient as GQLClient

logger = logging.getLogger(__name__)


async def get_exercise_with_children(
    input_data: GetCyberAttackDefenseExerciseInput, client: GQLClient
) -> GetCyberAttackDefenseExerciseDataResponse:
    """取得網路攻擊防禦演練各項資料
    - input_data: 請求資料
    - client: GraphQL 客戶端實例
    - return: 取得成功的回應資料
    - raise HTTPException: 如果驗證失敗或資料不正確，則拋出 HTTP 例外
    - raise HTTPException: 如果處理資料時發生錯誤，則拋出 HTTP 例外
    """
    try:
        result = await client.execute(
            "app/cyber_attack_defense_exercise/gql/get_cyber_attack_defense_exercise_by_management_id.gql",
            {"id": str(input_data.id)},
        )

        record = result["cyber_attack_defense_exercise_management_by_pk"]
        if not record:
            raise HTTPException(status_code=404, detail="找不到對應資料")

        # 資料轉換
        authority_profile = (
            AuthorityProfile(
                id=record["id"],
                authority_profile_agency_fill_in=[
                    AuthorityProfileAgencyFillInForm(**row)
                    for row in record["cyber_attack_defense_exercise_agency_contacts"]
                ]
                or None,
                authority_profile_agency_ipv4=[
                    AuthorityProfileAgencyIpv4Form(**row)
                    for row in record["cyber_attack_defense_exercise_agency_ipv4s"]
                ]
                or None,
                authority_profile_agency_ipv6=[
                    AuthorityProfileAgencyIpv6Form(**row)
                    for row in record["cyber_attack_defense_exercise_agency_ipv6s"]
                ]
                or None,
            )
            if record["cyber_attack_defense_exercise_agency_contacts"]
            else None
        )

        chief_survey_record = (
            record["cyber_attack_defense_exercise_chief_contact_surveys"] or [None]
        )[0]
        chief_contact_survey = (
            ChiefContactSurveyForm(
                authority_name=chief_survey_record["authority_name"],
                editor=chief_survey_record["editor"],
                editor_contact_phone=chief_survey_record["editor_contact_phone"],
                secondary_contact_name=chief_survey_record["secondary_contact_name"],
                secondary_contact_phone=chief_survey_record["secondary_contact_phone"],
                mail_server=chief_survey_record["mail_server"],
                chief_contact_person=[
                    ChiefContactPersonForm(**p)
                    for p in record[
                        "cyber_attack_defense_exercise_chief_contact_persons"
                    ]
                ]
                or None,
            )
            if chief_survey_record
            else None
        )

        se_public = (record["cyber_attack_defense_exercise_se_excluded_ips"] or [None])[
            0
        ]
        excluded_ip = (
            SocialEngineeringExcludedPublicIPForm(
                authority_name=se_public["authority_name"],
                editor=se_public["editor"],
                editor_contact_phone=se_public["editor_contact_phone"],
                secondary_contact_name=se_public["secondary_contact_name"],
                secondary_contact_phone=se_public["secondary_contact_phone"],
                social_engineering_excluded_ip_list=[
                    SocialEngineeringExcludedIPList(**ip)
                    for ip in record[
                        "cyber_attack_defense_exercise_excluded_public_ip_lists"
                    ]
                ]
                or None,
            )
            if se_public
            else None
        )

        return GetCyberAttackDefenseExerciseDataResponse(
            id=record["id"],
            authority_profile=authority_profile,
            authority_system_inventory=[
                AuthoritySystemInventory(**row)
                for row in record["cyber_attack_defense_exercise_system_inventories"]
            ]
            or None,
            authority_excluded_system_inventory=[
                AuthorityExcludedSystemInventoryForm(**row)
                for row in record[
                    "cyber_attack_defense_exercise_excluded_system_inventories"
                ]
            ]
            or None,
            chief_contact_survey=chief_contact_survey,
            social_engineering_excluded_public_ip=excluded_ip,
        )
    except Exception as e:
        logger.error(f"處理網路攻防演練取得資料失敗: {e}")
        raise HTTPException(status_code=500, detail="處理資料時發生錯誤")


async def edit_exercise_with_children(
    input_data: PostEditCyberAttackDefenseExerciseInput,
    client: GQLClient,
    save_mode: bool = False,
) -> None:
    """編輯網路攻擊防禦演練各項資料
    - input_data: 請求資料
    - client: GraphQL 客戶端實例
    - save_mode: 是否為儲存模式，預設為 False
    - return: 無返回值
    - raise HTTPException: 如果驗證失敗或資料不正確，則拋出 HTTP 例外
    - raise HTTPException: 如果處理資料時發生錯誤，則拋出 HTTP 例外
    """
    try:
        # 儲存模式更新主表
        if save_mode:
            try:
                await client.execute(
                    "app/cyber_attack_defense_exercise_management/gql/edit_fill_status_and_submit.gql",
                    {
                        "id": str(input_data.id),
                        "fill_status": True,
                        "fill_date": datetime.today().date(),
                        "last_submit_at": datetime.now(timezone.utc),
                    },
                )
            except Exception as e:
                logger.error(f"主表更新失敗: {e}")
                raise HTTPException(status_code=500, detail="主表資料更新失敗")

        # 刪除舊子表資料
        try:
            await client.execute(
                "app/cyber_attack_defense_exercise/gql/delete_sub_table_item.gql",
                {"id": str(input_data.id)},
            )
        except Exception as e:
            logger.error(f"子表資料刪除失敗: {e}")
            raise HTTPException(status_code=500, detail="刪除子表資料失敗")

        # 轉換物件
        def prepare_objects(model_list, extra=None, reorder=True):
            if not model_list:
                return []
            return [
                {
                    **item.model_dump(exclude_none=True),
                    "cyber_attack_defense_exercise_management_id": str(input_data.id),
                    "is_deleted": False,
                    "order_num": (
                        idx + 1 if reorder else item.order_num
                    ),  # 重新分配順序編號
                    **(extra or {}),
                }
                for idx, item in enumerate(model_list)
            ]

        # 各區段更新函式
        async def update_agency_profile():
            if not input_data.authority_profile:
                return
            try:
                await client.execute(
                    "app/cyber_attack_defense_exercise/gql/edit_agency_contact.gql",
                    {
                        "objects": prepare_objects(
                            input_data.authority_profile.authority_profile_agency_fill_in
                        )
                    },
                )
                await client.execute(
                    "app/cyber_attack_defense_exercise/gql/edit_agency_ipv4.gql",
                    {
                        "objects": prepare_objects(
                            input_data.authority_profile.authority_profile_agency_ipv4
                        )
                    },
                )
                await client.execute(
                    "app/cyber_attack_defense_exercise/gql/edit_agency_ipv6.gql",
                    {
                        "objects": prepare_objects(
                            input_data.authority_profile.authority_profile_agency_ipv6
                        )
                    },
                )
            except Exception as e:
                logger.error(f"編輯機關聯絡與 IP 區段失敗: {e}")
                raise HTTPException(
                    status_code=500, detail="編輯機關聯絡與 IP 區段失敗"
                )

        async def update_system_inventory():
            try:
                if input_data.authority_system_inventory:
                    await client.execute(
                        "app/cyber_attack_defense_exercise/gql/edit_system_inventory.gql",
                        {
                            "objects": prepare_objects(
                                input_data.authority_system_inventory
                            )
                        },
                    )
                if input_data.authority_excluded_system_inventory:
                    await client.execute(
                        "app/cyber_attack_defense_exercise/gql/edit_excluded_system_inventory.gql",
                        {
                            "objects": prepare_objects(
                                input_data.authority_excluded_system_inventory
                            )
                        },
                    )
            except Exception as e:
                logger.error(f"編輯系統清冊失敗: {e}")
                raise HTTPException(status_code=500, detail="編輯系統清冊失敗")

        async def update_chief_contact():
            if not input_data.chief_contact_survey:
                return
            try:
                survey = input_data.chief_contact_survey.model_dump(exclude_none=True)
                persons = survey.pop("chief_contact_person", [])
                survey_obj = {
                    **survey,
                    "cyber_attack_defense_exercise_management_id": str(input_data.id),
                }
                await client.execute(
                    "app/cyber_attack_defense_exercise/gql/edit_chief_contact_survey.gql",
                    {"object": survey_obj},
                )

                if persons:
                    # 重新分配 order_num，確保順序從 1 開始且連續
                    # 使用 management_id 而不是 survey_id
                    await client.execute(
                        "app/cyber_attack_defense_exercise/gql/edit_chief_contact_persons.gql",
                        {
                            "objects": [
                                {
                                    **p,
                                    "cyber_attack_defense_exercise_management_id": str(
                                        input_data.id
                                    ),
                                    "order_num": idx + 1,  # 重新分配順序編號
                                }
                                for idx, p in enumerate(persons)
                            ]
                        },
                    )
            except Exception as e:
                logger.error(f"編輯主要聯絡人調查失敗: {e}")
                raise HTTPException(status_code=500, detail="編輯主要聯絡人調查失敗")

        async def update_excluded_ip():
            if not input_data.social_engineering_excluded_public_ip:
                return
            try:
                se = input_data.social_engineering_excluded_public_ip.model_dump(
                    exclude_none=True
                )
                ip_list = se.pop("social_engineering_excluded_ip_list", [])
                se_obj = {
                    **se,
                    "cyber_attack_defense_exercise_management_id": str(input_data.id),
                }
                await client.execute(
                    "app/cyber_attack_defense_exercise/gql/edit_se_excluded_ip.gql",
                    {"object": se_obj},
                )
                # 即使 ip_list 為空也要處理，確保所有 IP 都被正確保存
                if ip_list is not None:  # 改為檢查是否為 None，而不是空陣列
                    ip_list_dicts = [
                        {
                            **(
                                ip.model_dump(exclude_none=True)
                                if hasattr(ip, "model_dump")
                                else ip
                            ),
                            "cyber_attack_defense_exercise_management_id": str(
                                input_data.id
                            ),
                            "order_num": idx + 1,  # 重新分配順序編號
                        }
                        for idx, ip in enumerate(ip_list)
                    ]
                    logger.info(f"準備保存 {len(ip_list_dicts)} 個排除 IP 記錄")
                    await client.execute(
                        "app/cyber_attack_defense_exercise/gql/edit_excluded_public_ip_list.gql",
                        {"objects": ip_list_dicts},
                    )
            except Exception as e:
                logger.error(f"編輯社交工程排除 IP 失敗: {e}")
                raise HTTPException(status_code=500, detail="編輯社交工程排除 IP 失敗")

        # 執行所有子段落
        await update_agency_profile()
        await update_system_inventory()
        await update_chief_contact()
        await update_excluded_ip()

    except Exception as e:
        logger.exception(f"處理網路攻擊防禦演練編輯失敗: {e}")
        raise HTTPException(status_code=500, detail="編輯資料時發生錯誤")
