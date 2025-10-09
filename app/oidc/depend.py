from ory_hydra_client import ApiClient, Configuration
from ory_hydra_client.api.o_auth2_api import OAuth2Api

from app.core.config import HYDRA_ADMIN_HOST


def get_hydra_client() -> OAuth2Api:
    config = Configuration(HYDRA_ADMIN_HOST)
    return OAuth2Api(ApiClient(config))
