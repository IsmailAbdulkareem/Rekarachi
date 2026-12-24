"""S2: validate configuration without contacting external services."""

import json
from uuid import UUID

import pytest
from pydantic import ValidationError

from setup_fixtures import (
    LOCAL_ORIGIN,
    MANAGER_ID,
    PREVIEW_ORIGIN,
    REDACTION_MARKER,
    SUPABASE_PROJECT,
    SUPABASE_PUBLISHABLE_KEY,
    synthetic_environment,
)


@pytest.fixture
def configured(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for key, value in synthetic_environment().items():
        monkeypatch.setenv(key, value)


def test_valid_configuration(configured):
    from app.settings import Settings

    settings = Settings()
    assert settings.management_supabase_user_id == UUID(MANAGER_ID)
    assert str(settings.supabase_url).rstrip("/") == SUPABASE_PROJECT
    assert settings.supabase_publishable_key.get_secret_value() == SUPABASE_PUBLISHABLE_KEY
    assert SUPABASE_PUBLISHABLE_KEY not in repr(settings)
    assert settings.allowed_origins == [LOCAL_ORIGIN, PREVIEW_ORIGIN]
    assert settings.database_url.get_secret_value() == synthetic_environment()["DATABASE_URL"]
    assert REDACTION_MARKER not in repr(settings)


def test_local_file_and_environment_precedence(tmp_path, monkeypatch):
    from app.settings import Settings

    monkeypatch.chdir(tmp_path)
    env = synthetic_environment()
    for key in env:
        monkeypatch.delenv(key, raising=False)
    (tmp_path / ".env").write_text(
        "\n".join(f"{key}={value}" for key, value in env.items()), encoding="utf-8"
    )
    monkeypatch.setenv("ALLOWED_ORIGINS", json.dumps([LOCAL_ORIGIN]))
    settings = Settings()
    assert settings.allowed_origins == [LOCAL_ORIGIN]
    assert settings.management_supabase_user_id == UUID(MANAGER_ID)


@pytest.mark.parametrize(
    "origin",
    [
        "https://*.example.invalid",
        "https://user@example.invalid",
        "https://example.invalid?query",
        "https://example.invalid#fragment",
        "ftp://example.invalid",
        "https://example.invalid:99999",
    ],
)
def test_reject_non_origins(configured, monkeypatch, origin):
    from app.settings import Settings

    monkeypatch.setenv("ALLOWED_ORIGINS", json.dumps([origin]))
    with pytest.raises(ValidationError, match="(?i)allowed_origins"):
        Settings()
