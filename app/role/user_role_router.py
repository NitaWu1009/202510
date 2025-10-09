from fastapi import APIRouter, Depends

from app.helper.graphql.client import get_gql_client
from app.helper.hasura.resource import auth_hasura_model
from app.helper.hasura.schema import HasuraModelPayload

router = APIRouter()


@router.post(
    "/trigger/change", name="user role: trigger creation and deletion of user role"
)
async def trigger_create_delete_user_role(
    hasura_model_payload: HasuraModelPayload, _=Depends(auth_hasura_model)
):
    """trigger creation and deletion: update user perm for user role updated"""
    if hasura_model_payload.event.data["new"]:
        user_id = hasura_model_payload.event.data["new"]["user_id"]
    else:
        user_id = hasura_model_payload.event.data["old"]["user_id"]

    # get roles of the affected users
    async with get_gql_client() as c:
        results = await c.execute(
            "app/role/gql/get_perm_by_user_ids.gql", {"user_ids": [user_id]}
        )
        user_roles = results["user_role"]

    # get perms of the affected users
    all_perms = list()
    for user_role in user_roles:
        role_perms = user_role["role"]["role_perms"]
        role_perms = [perm["perm_code"] for perm in role_perms]
        all_perms.extend(role_perms)

    # update user_perms
    all_perms = list(set(all_perms))
    all_perms = [{"perm_code": perm, "user_id": user_id} for perm in all_perms]
    async with get_gql_client() as c:
        await c.execute(
            "app/role/gql/update_user_perms.gql",
            {"user_ids": [user_id], "objects": all_perms},
        )
