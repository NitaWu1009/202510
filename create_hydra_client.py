"""建立 OAuth2 Client"""

from typing import List
from uuid import uuid4

from ory_hydra_client import ApiClient, Configuration
from ory_hydra_client.api.jwk_api import CreateJsonWebKeySet, JwkApi
from ory_hydra_client.api.o_auth2_api import OAuth2Api, OAuth2Client
from ory_hydra_client.model.string_slice_json_format import StringSliceJSONFormat

from app.core.config import HYDRA_ADMIN_HOST


def create(name: str, uris: List[str]):
    api = OAuth2Api(ApiClient(Configuration(HYDRA_ADMIN_HOST)))
    req = OAuth2Client(
        client_name=name,
        grant_types=StringSliceJSONFormat(["authorization_code", "refresh_token"]),
        response_types=StringSliceJSONFormat(["code", "id_token"]),
        scope="openid offline_access email",
        token_endpoint_auth_method="none",
        redirect_uris=StringSliceJSONFormat(uris),
        post_logout_redirect_uris=StringSliceJSONFormat(uris),
        contacts=StringSliceJSONFormat([]),
        audience=StringSliceJSONFormat(uris),
    )

    client = api.create_o_auth2_client(req)
    print(client)
    print(client.client_id)

    # set
    client = api.set_o_auth2_client_lifespans(
        client.client_id,
        **{
            "o_auth2_client_token_lifespans": {
                "client_credentials_grant_access_token_lifespan": "2h",
                "implicit_grant_access_token_lifespan": "2h",
                "implicit_grant_id_token_lifespan": "5m",
                "jwt_bearer_grant_access_token_lifespan": "2h",
                "refresh_token_grant_id_token_lifespan": "5m",
                "authorization_code_grant_access_token_lifespan": "30m",
                "authorization_code_grant_id_token_lifespan": "5m",
                "authorization_code_grant_refresh_token_lifespan": "24h",
                "refresh_token_grant_access_token_lifespan": "30m",
                "refresh_token_grant_refresh_token_lifespan": "24h",
                "refresh_token_grant_refresh_token_idle_timeout": "30m",
            },
        },
    )

    print(client)


def create_jwk():
    api = JwkApi(ApiClient(Configuration(HYDRA_ADMIN_HOST)))
    req = CreateJsonWebKeySet(
        alg="RS256", use="sig", kid=str(uuid4()), key_ops=["sign", "verify"]
    )

    resp = api.create_json_web_key_set("hydra.openid.id-token", req)
    print(resp)


create_jwk()
create(
    "muki",
    [
        "https://openidconnect.net/callback",
        "https://vue--app--acs-page--mukifrank0000.coder.ap-mic.com/callback",
        "https://oauth.pstmn.io/v1/browser-callback",
    ],
)
