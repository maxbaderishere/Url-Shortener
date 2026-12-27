import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from testcontainers.community.postgres import PostgresContainer
from testcontainers.community.redis import RedisContainer

import main
from src.core.config import settings
from src.models.base import Base


@pytest.fixture(scope="session")
def postgres_url():
    with PostgresContainer(
        "postgres:18-alpine", username="test", password="test", dbname="test", driver="asyncpg"
    ) as postgres:
        yield postgres.get_connection_url()


@pytest.fixture(scope="session")
def redis_container():
    with RedisContainer("redis:8-alpine") as container:
        yield container


@pytest.fixture
async def empty_db(postgres_url, monkeypatch):
    engine = create_async_engine(postgres_url, poolclass=NullPool)
    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr("src.db.base.engine", engine)
    monkeypatch.setattr("src.db.session.session_maker", session_maker)
    monkeypatch.setattr("src.tasks.session_maker", session_maker)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    yield session_maker
    await engine.dispose()


@pytest.fixture
async def db(empty_db):
    async with empty_db.begin() as session:
        conn = await session.connection()
        await conn.run_sync(Base.metadata.create_all)
    return empty_db


@pytest.fixture
async def saved_url(db, url):
    async with db.begin() as session:
        session.add(url)
    return url


@pytest.fixture
async def client():
    transport = ASGITransport(app=main.app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url=settings.base_url) as client:
        yield client


@pytest.fixture
def kiq(mocker):
    return mocker.patch.object(main.increment_clicks, "kiq", new_callable=mocker.AsyncMock)
