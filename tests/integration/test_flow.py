import asyncio

import pytest
from redis.asyncio import BlockingConnectionPool
from sqlalchemy import func, select
from taskiq.api import run_receiver_task

import main
from src.models.url import URL


@pytest.fixture
def redis(redis_container, monkeypatch):
    redis = redis_container.get_client()
    redis.flushall()
    host = redis_container.get_container_host_ip()
    port = redis_container.get_exposed_port(redis_container.port)
    pool = BlockingConnectionPool.from_url(f"redis://{host}:{port}/0")
    monkeypatch.setattr(main.broker, "connection_pool", pool)
    yield redis
    redis.close()


@pytest.fixture
async def running_app(empty_db, redis):
    async with main.lifespan(main.app):
        yield


@pytest.fixture
async def worker(running_app, monkeypatch):
    monkeypatch.setattr(main.broker, "is_worker_process", True)
    task = asyncio.create_task(run_receiver_task(main.broker))
    yield
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


async def wait_for_clicks(db, slug, expected):
    async with asyncio.timeout(10):
        while True:
            async with db() as session:
                clicks = await session.scalar(select(URL.clicks).where(URL.slug == slug))
            if clicks == expected:
                return
            await asyncio.sleep(0.05)


async def test_created_link_redirects(running_app, client, redis, long_url):
    link = (await client.post("/", json={"long_url": long_url})).json()

    response = await client.get(link)

    assert response.status_code == 302
    assert response.headers["Location"] == long_url
    assert redis.xlen(main.broker.queue_name) == 1


async def test_worker_counts_visit(worker, client, empty_db, long_url):
    link = (await client.post("/", json={"long_url": long_url})).json()

    await client.get(link)

    await wait_for_clicks(empty_db, link.rsplit("/", 1)[-1], expected=1)


async def test_lifespan(empty_db, redis, mocker):
    startup = mocker.spy(main.broker, "startup")
    shutdown = mocker.spy(main.broker, "shutdown")

    async with main.lifespan(main.app):
        startup.assert_awaited_once()
        shutdown.assert_not_awaited()
        async with empty_db() as session:
            assert await session.scalar(select(func.count()).select_from(URL)) == 0

    shutdown.assert_awaited_once()
