import asyncio
import re

import pytest
from sqlalchemy import select

from src.core.config import settings
from src.models.url import URL


async def get_urls(db):
    async with db() as session:
        return (await session.scalars(select(URL))).all()


async def test_returns_short_link(db, client, long_url):
    response = await client.post("/", json={"long_url": long_url})

    assert response.status_code == 200
    assert re.fullmatch(re.escape(settings.base_url) + "/[a-zA-Z0-9]{6}", response.json())


async def test_saves_url(db, client, long_url):
    response = await client.post("/", json={"long_url": long_url})

    [url] = await get_urls(db)
    assert url.long_url == long_url
    assert response.json() == f"{settings.base_url}/{url.slug}"
    assert url.clicks == 0


async def test_same_url_returns_same_link(db, client, long_url):
    first = await client.post("/", json={"long_url": long_url})
    second = await client.post("/", json={"long_url": long_url})

    assert second.status_code == 200
    assert second.json() == first.json()
    assert len(await get_urls(db)) == 1


async def test_equivalent_urls_return_same_link(db, client):
    first = await client.post("/", json={"long_url": "https://example.com"})
    second = await client.post("/", json={"long_url": "https://example.com/"})

    assert second.json() == first.json()
    assert len(await get_urls(db)) == 1


async def test_different_urls_return_different_links(db, client):
    first = await client.post("/", json={"long_url": "https://example.com/1"})
    second = await client.post("/", json={"long_url": "https://example.com/2"})

    assert first.json() != second.json()
    assert len(await get_urls(db)) == 2


@pytest.mark.parametrize(
    "body",
    [
        pytest.param('{"long_url": "not-a-url"}', id="invalid-url"),
        pytest.param("{}", id="no-field"),
        pytest.param("", id="empty-body"),
        pytest.param('{"long_url": ', id="broken-json"),
    ],
)
async def test_invalid_body_is_rejected(db, client, body):
    response = await client.post("/", content=body, headers={"Content-Type": "application/json"})

    assert response.status_code == 422
    assert await get_urls(db) == []


async def test_link_uses_base_url_from_settings(db, client, long_url, monkeypatch):
    monkeypatch.setattr(settings, "base_url", "https://sho.rt")

    created = await client.post("/", json={"long_url": long_url})
    existing = await client.post("/", json={"long_url": long_url})

    assert created.json().startswith("https://sho.rt/")
    assert existing.json() == created.json()


async def test_slug_collision_does_not_return_broken_link(db, client, kiq, saved_url, mocker):
    mocker.patch("main.generate_random_slug", side_effect=[saved_url.slug, "fresh1"])

    response = await client.post("/", json={"long_url": "https://example.com/new"})

    assert response.status_code == 200
    redirect = await client.get(response.json())
    assert redirect.headers.get("Location") == "https://example.com/new"


async def test_parallel_requests_return_same_working_link(db, client, long_url):
    responses = await asyncio.gather(
        *(client.post("/", json={"long_url": long_url}) for _ in range(10))
    )

    assert {response.status_code for response in responses} == {200}
    [url] = await get_urls(db)
    assert {response.json() for response in responses} == {f"{settings.base_url}/{url.slug}"}
