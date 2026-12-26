from sqlalchemy import update
from taskiq_redis import RedisStreamBroker

from src.core.config import settings
from src.db.session import session_maker
from src.models.url import URL

broker = RedisStreamBroker(
    url=settings.redis_url.get_secret_value(), 
    maxlen=10_000,
)

@broker.task
async def increment_clicks(url_id: int):
    async with session_maker.begin() as session:
        stmt = (
            update(URL)
            .where(URL.id == url_id)
            .values(clicks=URL.clicks +1)
        )
        await session.execute(stmt)