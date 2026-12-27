import os

os.environ.update(
    DATABASE_URL="postgresql+asyncpg://test:test@127.0.0.1:1/test",
    REDIS_URL="redis://127.0.0.1:1/0",
    SECRET_KEY="test",
)

import pytest

from src.models.url import URL


@pytest.fixture
def long_url() -> str:
    return "https://atlantic-school.com.br/"

@pytest.fixture
def slug() -> str:
    return "abcdef"


@pytest.fixture
def url(long_url, slug) -> URL:
    return URL(long_url=long_url, slug=slug)
