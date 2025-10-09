from fastapi import APIRouter, Depends

from app.helper.graphql.client import get_gql_client
from app.helper.hasura.resource import auth_hasura_model
from app.helper.hasura.schema import HasuraModelPayload

router = APIRouter()


@router.post("/trigger/update", name="role perm: trigger updated of role perms")
async def trigger_role_perm_update(
    hasura_model_payload: HasuraModelPayload, _=Depends(auth_hasura_model)
):
    """trigger creation / deletion: update user perm for update role perm"""
    if hasura_model_payload.event.data["new"]:
        role_id = hasura_model_payload.event.data["new"]["role_id"]
    else:
        role_id = hasura_model_payload.event.data["old"]["role_id"]

    # get the affected users
    async with get_gql_client() as c:
        results = await c.execute(
            "app/role/gql/get_users_by_role.gql", {"role_id": role_id}
        )
        user_roles = results["user_role"]
    user_ids = [user_role["user_id"] for user_role in user_roles]

    # get roles of the affected users
    async with get_gql_client() as c:
        results = await c.execute(
            "app/role/gql/get_perm_by_user_ids.gql", {"user_ids": user_ids}
        )
        user_roles = results["user_role"]

    # get perms of the affected users
    user_perms = dict()
    for user_role in user_roles:
        user_id = user_role["user_id"]
        role_perms = user_role["role"]["role_perms"]
        role_perms = [perm["perm_code"] for perm in role_perms]
        if user_perms.get(user_id):
            perms = user_perms.get(user_id)
            perms.extend(role_perms)
        else:
            user_perms[user_id] = role_perms

    # update user_perms
    dele_user_ids, insert_user_perms = [], []
    for user_id, perms in user_perms.items():
        perms = list(set(perms))
        perms = [{"perm_code": perm, "user_id": user_id} for perm in perms]
        insert_user_perms.extend(perms)
        dele_user_ids.append(user_id)

    async with get_gql_client() as c:
        await c.execute(
            "app/role/gql/update_user_perms.gql",
            {"user_ids": dele_user_ids, "objects": insert_user_perms},
        )
