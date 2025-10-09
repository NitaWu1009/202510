import json
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from gql import Client, gql
from gql.transport.aiohttp import AIOHTTPTransport

from app.core.config import HASURA_ENDPOINT, SECRETS_HASURA


class CustomEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, UUID):
            return str(obj)
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        return json.JSONEncoder.default(self, obj)


def json_serializer(obj: Any):
    return json.dumps(obj, cls=CustomEncoder)


class GraphQLClient:
    def __init__(self, url, headers):
        self._client = Client(
            transport=AIOHTTPTransport(
                url=url, headers=headers, json_serialize=json_serializer
            )
        )
        self._session = None

    def load_query(self, path):
        with open(path) as f:
            return gql(f.read())

    async def connect(self):
        self._session = await self._client.connect_async(reconnecting=True)

    async def close(self):
        await self._client.close_async()

    async def execute(self, path, variable_values):
        query = self.load_query(path)
        return await self._session.execute(query, variable_values=variable_values)


@asynccontextmanager
async def get_gql_client():
    try:
        client = GraphQLClient(
            url=HASURA_ENDPOINT,
            headers={"x-hasura-admin-secret": SECRETS_HASURA},
        )
        await client.connect()
        yield client
    finally:
        await client.close()


class FlexibleGraphQLClient:
    def __init__(self, inner_client: GraphQLClient):
        self.inner = inner_client

    @staticmethod
    def _is_path(s: str) -> bool:
        return (
            isinstance(s, str)
            and len(s) < 256
            and Path(s).exists()
            and s.endswith((".gql", ".graphql"))
        )

    def _load_query(self, query_or_path: str):
        if self._is_path(query_or_path):
            return self.inner.load_query(query_or_path)
        else:
            from gql import gql

            return gql(query_or_path)

    async def execute(self, query_or_path: str, variable_values: dict):
        query = self._load_query(query_or_path)
        return await self.inner._session.execute(query, variable_values=variable_values)


@asynccontextmanager
async def get_flexible_gql_client():
    async with get_gql_client() as client:
        yield FlexibleGraphQLClient(client)
