from contextlib import nullcontext

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_session


@pytest.fixture
def session(mocker):
    session = mocker.AsyncMock(spec=AsyncSession)
    mocker.patch("src.db.session.session_maker", return_value=nullcontext(session))
    return session


async def test_commits_on_success(session):
    dependency = get_session()

    assert await anext(dependency) is session
    session.commit.assert_not_awaited()

    with pytest.raises(StopAsyncIteration):
        await anext(dependency)

    session.commit.assert_awaited_once()
    session.rollback.assert_not_awaited()


async def test_rolls_back_and_reraises_integrity_error(session):
    error = IntegrityError("INSERT", {}, Exception("duplicate key"))
    session.commit.side_effect = error
    dependency = get_session()
    await anext(dependency)

    with pytest.raises(IntegrityError) as exc_info:
        await anext(dependency)

    assert exc_info.value is error
    session.rollback.assert_awaited_once()


async def test_does_not_commit_when_handler_fails(session):
    error = HTTPException(status_code=404)
    dependency = get_session()
    await anext(dependency)

    with pytest.raises(HTTPException) as exc_info:
        await dependency.athrow(error)

    assert exc_info.value is error
    session.commit.assert_not_awaited()
