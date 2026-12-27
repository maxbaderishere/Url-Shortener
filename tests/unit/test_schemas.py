import pytest
from pydantic import ValidationError

from src.schemas.url import URLCreate


@pytest.mark.parametrize(
    "long_url",
    [
        pytest.param("http://example.com/", id="http"),
        pytest.param("https://example.com/", id="https"),
        pytest.param("https://example.com:8080/page", id="port"),
        pytest.param("https://example.com/page?a=1&b=2", id="query"),
        pytest.param("https://example.com/page#section", id="fragment"),
    ],
)
def test_valid_url_is_accepted(long_url):
    data = URLCreate(long_url=long_url)

    assert str(data.long_url) == long_url


@pytest.mark.parametrize(
    "raw, expected",
    [
        pytest.param("https://example.com", "https://example.com/", id="adds-slash"),
        pytest.param("HTTPS://EXAMPLE.com/Path", "https://example.com/Path", id="lowercases-scheme-and-host"),
        pytest.param("https://example.com:443/a", "https://example.com/a", id="drops-default-port"),
        pytest.param("https://example.com/a b", "https://example.com/a%20b", id="encodes-space"),
        pytest.param("https://пример.рф/", "https://xn--e1afmkfd.xn--p1ai/", id="punycode"),
    ],
)
def test_long_url_is_normalized(raw, expected):
    data = URLCreate(long_url=raw)

    assert str(data.long_url) == expected


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param("", id="empty"),
        pytest.param("example.com", id="no-scheme"),
        pytest.param("http://", id="no-host"),
        pytest.param("ftp://example.com/", id="ftp"),
        pytest.param("javascript:alert(1)", id="javascript"),
        pytest.param(None, id="none"),
        pytest.param(123, id="number"),
    ],
)
def test_invalid_url_is_rejected(raw):
    with pytest.raises(ValidationError):
        URLCreate(long_url=raw)


def test_long_url_is_required():
    with pytest.raises(ValidationError):
        URLCreate()


def test_url_of_max_length_is_accepted():
    long_url = "https://example.com/".ljust(2083, "a")

    assert str(URLCreate(long_url=long_url).long_url) == long_url


def test_too_long_url_is_rejected():
    with pytest.raises(ValidationError):
        URLCreate(long_url="https://example.com/".ljust(2084, "a"))
