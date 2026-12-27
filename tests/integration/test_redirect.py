import pytest
from taskiq.exceptions import SendTaskError

from src.models.url import URL


async def test_redirects_to_long_url(client, kiq, saved_url):
    response = await client.get(f"/{saved_url.slug}")

    assert response.status_code == 302
    assert response.headers["Location"] == saved_url.long_url
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize(
    "long_url",
    [
        pytest.param("https://example.com/page?a=1&b=2", id="query"),
        pytest.param("https://example.com/page#section", id="fragment"),
        pytest.param("https://example.com/%D0%BF%D1%83%D1%82%D1%8C?q=%D1%82", id="cyrillic"),
    ],
)
async def test_location_is_not_changed(client, kiq, saved_url, long_url):
    response = await client.get(f"/{saved_url.slug}")

    assert response.headers["Location"] == long_url


async def test_queues_one_visit(client, kiq, db, saved_url):
    async with db.begin() as session:
        other = URL(long_url="https://example.com/other", slug="other1")
        session.add(other)

    await client.get(f"/{other.slug}")

    kiq.assert_awaited_once_with(other.id)


async def test_unknown_slug(client, kiq, db):
    response = await client.get("/absent")

    assert response.status_code == 404
    assert response.json() == {"detail": "No such url"}
    kiq.assert_not_awaited()


async def test_slug_is_case_sensitive(client, kiq, saved_url):
    response = await client.get(f"/{saved_url.slug.upper()}")

    assert response.status_code == 404


@pytest.mark.parametrize("path, status_code", [("/", 405), ("/a/b", 404)])
async def test_path_is_not_a_slug(client, path, status_code):
    response = await client.get(path)

    assert response.status_code == status_code


@pytest.mark.parametrize("slug", ["docs"])
async def test_docs_page_wins_over_slug(client, kiq, saved_url):
    response = await client.get("/docs")

    assert response.status_code == 200
    assert "swagger-ui" in response.text


async def test_unavailable_queue_returns_500(client, kiq, saved_url):
    kiq.side_effect = SendTaskError()

    response = await client.get(f"/{saved_url.slug}")

    assert response.status_code == 500
