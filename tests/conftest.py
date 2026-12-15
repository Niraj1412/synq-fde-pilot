import asyncio
import os
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from psycopg import AsyncConnection

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql://postgres:postgres@localhost:55432/synq_test",
)
os.environ.setdefault("DATABASE_URL", TEST_DATABASE_URL)
os.environ.setdefault(
    "CREDENTIALS_JSON",
    '{"bootstrap":{"identity":"bootstrap","company":"bootstrap","role":"feed"}}',
)

from app.config import Principal, RuntimeConfig  # noqa: E402
from app.main import create_app  # noqa: E402

TOKENS = {
    "alder-feed-token": Principal(identity="alder_feed", company="alder", role="feed"),
    "birch-feed-token": Principal(identity="birch_feed", company="birch", role="feed"),
    "alder-ops-token": Principal(identity="alder_ops", company="alder", role="operations"),
    "alder-fin-token": Principal(identity="alder_fin", company="alder", role="finance"),
    "birch-ops-token": Principal(identity="birch_ops", company="birch", role="operations"),
    "birch-fin-token": Principal(identity="birch_fin", company="birch", role="finance"),
}


@pytest_asyncio.fixture(autouse=True)
async def migrated_database():
    try:
        conn = await AsyncConnection.connect(TEST_DATABASE_URL)
    except Exception as exc:
        pytest.fail(
            f"Postgres is required for these integration tests ({TEST_DATABASE_URL}): {exc}"
        )
    async with conn:
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version text PRIMARY KEY,
                applied_at timestamptz NOT NULL DEFAULT now()
            )
            """
        )
        exists = await (
            await conn.execute("SELECT to_regclass('public.document_events')")
        ).fetchone()
        if exists[0] is None:
            sql = open("migrations/001_initial.sql", encoding="utf-8").read()
            await conn.execute(sql)
            await conn.execute(
                "INSERT INTO schema_migrations (version) VALUES ('001_initial.sql') ON CONFLICT DO NOTHING"
            )


@pytest_asyncio.fixture(autouse=True)
async def clean_database(migrated_database):
    async with await AsyncConnection.connect(TEST_DATABASE_URL) as conn:
        await conn.execute("TRUNCATE document_events, documents RESTART IDENTITY")


@pytest_asyncio.fixture
async def client():
    config = RuntimeConfig(TEST_DATABASE_URL, TOKENS, pool_min_size=1, pool_max_size=10)
    app = create_app(config)
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as value:
            yield value


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def post_event(client):
    async def post(token: str, **event):
        return await client.post("/events", headers=auth(token), json=event)

    return post

