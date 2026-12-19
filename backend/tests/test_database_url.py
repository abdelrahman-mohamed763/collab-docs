import pytest

from app.database import normalize_url, resolve_database_url


@pytest.mark.parametrize(
    "given, expected",
    [
        ("postgresql://u:p@host/db?sslmode=require", "postgresql+psycopg://u:p@host/db?sslmode=require"),
        ("postgres://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgresql+psycopg://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("sqlite:///./app.db", "sqlite:///./app.db"),
    ],
)
def test_normalize_url(given, expected):
    assert normalize_url(given) == expected


def test_local_default_is_sqlite(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    assert resolve_database_url() == "sqlite:///./app.db"


def test_quotes_from_env_files_are_stripped(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", '"postgresql://u:p@host/db"')
    assert resolve_database_url() == "postgresql://u:p@host/db"


def test_missing_url_on_vercel_is_a_clear_error(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("VERCEL", "1")
    with pytest.raises(RuntimeError, match="DATABASE_URL is not set"):
        resolve_database_url()
