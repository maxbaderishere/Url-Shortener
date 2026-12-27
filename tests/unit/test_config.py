import pytest
from pydantic import ValidationError

from src.core.config import Settings

REQUIRED = {
    "DATABASE_URL": "postgresql+asyncpg://user:db-password@db:5432/shortener",
    "REDIS_URL": "redis://:redis-password@redis:6379/0",
    "SECRET_KEY": "very-secret-key",
}


@pytest.fixture
def clean_env(monkeypatch):
    for name in (*REQUIRED, "BASE_URL", "DEBUG"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def required_env(clean_env, monkeypatch):
    for name, value in REQUIRED.items():
        monkeypatch.setenv(name, value)


def test_values_are_read_from_env(required_env, monkeypatch):
    monkeypatch.setenv("BASE_URL", "https://sho.rt")
    monkeypatch.setenv("DEBUG", "true")

    settings = Settings(_env_file=None)

    assert settings.database_url.get_secret_value() == REQUIRED["DATABASE_URL"]
    assert settings.redis_url.get_secret_value() == REQUIRED["REDIS_URL"]
    assert settings.secret_key.get_secret_value() == REQUIRED["SECRET_KEY"]
    assert settings.base_url == "https://sho.rt"
    assert settings.debug is True


def test_defaults(required_env):
    settings = Settings(_env_file=None)

    assert settings.base_url == "http://127.0.0.1:8000"
    assert settings.debug is False


@pytest.mark.parametrize("name", REQUIRED)
def test_required_variable_is_missing(required_env, monkeypatch, name):
    monkeypatch.delenv(name)

    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None)

    assert [error["loc"] for error in exc_info.value.errors()] == [(name.lower(),)]


def test_unknown_variables_in_env_file_are_ignored(clean_env, tmp_path):
    env_file = tmp_path / ".env"
    lines = [f"{name}={value}" for name, value in REQUIRED.items()]
    env_file.write_text("\n".join([*lines, "POSTGRES_USER=user"]), encoding="utf-8")

    settings = Settings(_env_file=env_file)

    assert settings.secret_key.get_secret_value() == REQUIRED["SECRET_KEY"]
    assert not hasattr(settings, "postgres_user")


def test_secrets_are_hidden_in_repr(required_env):
    text = repr(Settings(_env_file=None))

    for value in REQUIRED.values():
        assert value not in text
