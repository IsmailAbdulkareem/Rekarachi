"""Required startup settings. Network readiness is checked separately."""

from uuid import UUID

from pydantic import (
    HttpUrl,
    Json,
    PostgresDsn,
    SecretStr,
    ValidationError,
    field_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
        enable_decoding=False,  # Let Json validation report malformed lists by field.
    )

    database_url: SecretStr

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value()
        if not raw.startswith(("postgresql://", "postgres://")):
            raise ValueError("Expected a PostgreSQL URL")
        PostgresDsn(raw)
        return value


class Settings(DatabaseSettings):
    clerk_secret_key: SecretStr | None = None
    clerk_issuer: str = ""
    management_supabase_user_id: UUID
    supabase_url: HttpUrl
    supabase_publishable_key: SecretStr
    allowed_origins: Json[list[str]]
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-flash-lite-latest"

    @field_validator("supabase_url")
    @classmethod
    def validate_supabase_url(cls, url: HttpUrl) -> HttpUrl:
        if (
            "*" in (url.host or "")
            or url.username is not None
            or url.password is not None
            or url.path not in ("", "/")
            or url.query is not None
            or url.fragment is not None
        ):
            raise ValueError("Expected the Supabase project origin")
        if url.scheme != "https" and url.host not in ("localhost", "127.0.0.1", "[::1]"):
            raise ValueError("Supabase project origin must use HTTPS")
        return url

    @field_validator("supabase_publishable_key")
    @classmethod
    def validate_supabase_publishable_key(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("Supabase publishable key is required")
        return value

    @field_validator("allowed_origins")
    @classmethod
    def validate_origins(cls, origins: list[str]) -> list[str]:
        if not origins:
            raise ValueError("At least one browser origin is required")
        for origin in origins:
            url = HttpUrl(origin)
            # Match the browser's serialized origin, without paths or credentials.
            if "*" in origin or url.username or url.password or str(url) != origin + "/":
                raise ValueError("Expected an explicit HTTP or HTTPS origin")
        return origins


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as exc:
        # Never log the original error, which can contain input values.
        fields = sorted({str(error["loc"][0]).upper() for error in exc.errors()})
        raise SystemExit("Invalid configuration: " + ", ".join(fields)) from None
