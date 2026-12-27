import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from src.db.base import init_db
from src.models.url import URL


async def test_init_db_creates_table_and_keeps_data(empty_db, url):
    await init_db()
    async with empty_db.begin() as session:
        session.add(url)

    await init_db()

    async with empty_db() as session:
        assert await session.scalar(select(func.count()).select_from(URL)) == 1


@pytest.mark.parametrize(
    "duplicate",
    [
        pytest.param({"slug": "other1"}, id="long_url"),
        pytest.param({"long_url": "https://example.com/other"}, id="slug"),
    ],
)
async def test_duplicates_are_rejected(db, saved_url, duplicate):
    values = {"long_url": saved_url.long_url, "slug": saved_url.slug, **duplicate}

    with pytest.raises(IntegrityError):
        async with db.begin() as session:
            session.add(URL(**values))
