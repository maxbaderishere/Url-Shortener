import asyncio

from src.models.url import URL
from src.tasks import increment_clicks


async def get_clicks(db, url_id):
    async with db() as session:
        return (await session.get_one(URL, url_id)).clicks


async def test_increments_clicks(db, saved_url):
    await increment_clicks(saved_url.id)
    assert await get_clicks(db, saved_url.id) == 1

    await increment_clicks(saved_url.id)
    await increment_clicks(saved_url.id)
    assert await get_clicks(db, saved_url.id) == 3


async def test_does_not_change_other_urls(db, saved_url):
    async with db.begin() as session:
        other = URL(long_url="https://example.com/other", slug="other1")
        session.add(other)

    await increment_clicks(other.id)

    assert await get_clicks(db, other.id) == 1
    assert await get_clicks(db, saved_url.id) == 0


async def test_unknown_id_changes_nothing(db, saved_url):
    await increment_clicks(saved_url.id + 1)

    assert await get_clicks(db, saved_url.id) == 0


async def test_parallel_visits_are_not_lost(db, saved_url):
    await asyncio.gather(*(increment_clicks(saved_url.id) for _ in range(10)))

    assert await get_clicks(db, saved_url.id) == 10
