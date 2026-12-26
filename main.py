from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import select

from slug_generator import generate_random_slug
from src.core.config import settings
from src.db.base import init_db
from src.db.session import SessionDep
from src.models.url import URL
from src.schemas.url import URLCreate
from src.tasks import broker, increment_clicks


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await broker.startup()
    yield
    await broker.shutdown()



app = FastAPI(title="Shortener", lifespan=lifespan)


@app.get("/{slug}")
async def get_url_by_slug(slug: str, session: SessionDep) -> RedirectResponse:
    stmt = select(URL).where(URL.slug == slug)
    result = await session.execute(stmt)
    url = result.scalar_one_or_none()
    if url is None:
        raise HTTPException(status_code=404, detail="No such url")
    await increment_clicks.kiq(url.id)
    return RedirectResponse(
        url=url.long_url,
        status_code=302,
        headers={"Cache-Control": "no-store"}
    )

@app.post("/")
async def generate_short_url(data: URLCreate, session: SessionDep):
    long_url = str(data.long_url)
    existing_url = await session.scalar(
        select(URL).where(URL.long_url == long_url)
    )
    if existing_url:
        return f"{settings.base_url}/{existing_url.slug}"
    slug = generate_random_slug()
    url = URL(long_url=long_url, slug=slug)
    session.add(url)
    return f"{settings.base_url}/{url.slug}"
    


