from datetime import datetime, timezone

from fastapi import HTTPException

from app.cyber_attack_defense_exercise_management.schema import (
    PostCreateCyberAttackDefenseExerciseManagementInput,
    PostDeleteCyberAttackDefenseExerciseManagementInput,
)
from app.helper.graphql.client import GraphQLClient as GQLClient
from app.utils.cronjob_service import (
    create_network_attack_drill_reminder_mail_schedule_job,
)


async def create_exercise_management_with_children(
    input_data: PostCreateCyberAttackDefenseExerciseManagementInput, client: GQLClient
) -> None:
    """
    建立網路攻擊防禦演練管理主表及其對應的多張子表資料。

    本函式將根據所提供的機關 ID 列表，查詢機關資訊，並為每筆機關建立一筆管理主表資料，
    之後依據每筆主表 ID 建立相關子表（如聯絡人、IP清單、系統清冊等），各子表的 order_num 預設為 1。

    Parameters:
        input_data (PostCreateCyberAttackDefenseExerciseManagementInput): 使用者提交的管理建立資料。
        client (GQLClient): GraphQL 客戶端實例，需已連線。

    Raises:
        HTTPException(404): 若無符合的機關資料。
        HTTPException(500): 其他任意錯誤，例如 Hasura 端錯誤、欄位缺失等。
    """
    try:
        # 1. 查詢機關資料
        authorities_result = await client.execute(
            "app/cyber_attack_defense_exercise_management/gql/get_authorities.gql",
            {"authority_ids": input_data.authorities},
        )
        authorities = authorities_result.get("authorities", [])
        if not authorities:
            raise HTTPException(status_code=404, detail="找不到符合的機關資料")

        now = datetime.now(timezone.utc)
        year = now.year

        # 2. 主表資料準備
        main_objects = [
            {
                "authority_id": a["id"],
                "authority_name": a["authority_name"],
                "type_name": a["type_name"],
                "fill_start_date": input_data.fill_start_date,
                "fill_end_date": input_data.fill_end_date,
                "exercise_type": input_data.exercise_type,
                "fill_status": False,
                "year": year,
            }
            for a in authorities
        ]

        insert_result = await client.execute(
            "app/cyber_attack_defense_exercise_management/gql/create_multiple_cyber_attack_defense_exercise_management.gql",
            {"objects": main_objects},
        )

        created = insert_result["insert_cyber_attack_defense_exercise_management"][
            "returning"
        ]

        # 3. 各子表 payload 通用處理器
        def gen_payload(
            gql_name: str, static_data: dict = None, order_num: bool = True
        ):
            static_data = static_data or {}
            return [
                {
                    **static_data,
                    **({"order_num": 1} if order_num else {}),
                    "cyber_attack_defense_exercise_management_id": m["id"],
                }
                for m in created
            ], gql_name

        # 4. 子表建立清單
        create_map = [
            gen_payload("create_multiple_agency_contact.gql"),
            gen_payload(
                "create_multiple_cyber_attack_defense_exercise_agency_ipv4.gql"
            ),
            gen_payload(
                "create_multiple_cyber_attack_defense_exercise_agency_ipv6.gql"
            ),
            gen_payload("create_multiple_chief_contact_survey.gql", order_num=False),
            gen_payload(
                "create_multiple_cyber_attack_defense_exercise_chief_contact_persons.gql"
            ),
            gen_payload(
                "create_multiple_cyber_attack_defense_exercise_se_excluded_ips.gql",
                order_num=False,
            ),
            gen_payload(
                "create_multiple_cyber_attack_defense_exercise_excluded_public_ip_list.gql"
            ),
            gen_payload(
                "create_multiple_cyber_attack_defense_exercise_system_inventory.gql"
            ),
            gen_payload(
                "create_multiple_cyber_attack_defense_exercise_excluded_system_inventory.gql"
            ),
        ]

        # 5. 執行子表建立
        for payload, gql_file in create_map:
            await client.execute(
                f"app/cyber_attack_defense_exercise_management/gql/{gql_file}",
                {"objects": payload},
            )

        # 6. 建立稽催信 job
        for item in created:
            resource_id = item.get("id")
            calculate_date = item.get("fill_end_date")
            await create_network_attack_drill_reminder_mail_schedule_job(
                resource_id=resource_id, calculate_date=calculate_date, payload={}
            )

    except HTTPException:
        raise  # 保留 HTTPException 原始錯誤訊息與狀態碼
    except Exception as e:
        # 捕捉其他未預期錯誤
        raise HTTPException(
            status_code=500,
            detail=f"建立網路攻擊防禦演練管理失敗: {str(e)}",
        )


async def delete_exercise_management_and_subtables(
    input_data: PostDeleteCyberAttackDefenseExerciseManagementInput, client: GQLClient
) -> None:
    """
    軟刪除一筆或多筆網路攻擊防禦演練管理主表資料及其所有子表資料。

    會依據傳入的管理 ID 或 ID 列表，對主表及其相關子表進行 is_deleted = true 的軟刪除處理。

    Parameters:
        input_data: 包含單筆或多筆 UUID 的輸入模型。
        client (GQLClient): GraphQL 客戶端實例。

    Raises:
        HTTPException(404): 若查無任何符合的主表資料。
        HTTPException(500): 未預期錯誤（如 Hasura 錯誤等）。
    """
    try:
        # 統一轉成 list[str]
        ids: list[str] = []
        if input_data.id:
            ids = [str(input_data.id)]
        elif input_data.ids:
            ids = [str(i) for i in input_data.ids]

        # 軟刪除子表
        await client.execute(
            "app/cyber_attack_defense_exercise_management/gql/delete_exercise_subtables.gql",
            {"management_ids": ids},
        )

        # 軟刪除主表
        result = await client.execute(
            "app/cyber_attack_defense_exercise_management/gql/delete_exercise_management.gql",
            {"ids": ids},
        )

        affected = result.get(
            "update_cyber_attack_defense_exercise_management", {}
        ).get("affected_rows", 0)

        if affected == 0:
            raise HTTPException(status_code=404, detail="查無符合的演練管理資料")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"刪除演練資料失敗: {str(e)}")
