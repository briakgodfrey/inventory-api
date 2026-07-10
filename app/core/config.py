"""
Centralized application configuration.

Everything the app needs to know about its environment lives here, read once
from environment variables (or a .env file in local dev). No module elsewhere
should read os.environ directly — they import `settings` from here instead.
This keeps configuration testable (you can override `Settings` in tests)
and keeps secrets out of code.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///./dev.db"

    # Auth / JWT
    secret_key: str = "change-me-in-production"  # noqa: S105 - default only, overridden by env in real use
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # App metadata
    app_name: str = "Inventory & Shipment Tracking API"
    environment: str = "development"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    """
    Cached so we parse the environment once per process, not on every import.
    Tests can bypass this by constructing Settings(...) directly.
    """
    return Settings()


settings = get_settings()
