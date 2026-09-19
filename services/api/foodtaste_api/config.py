from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEVELOPMENT_AUTH_SECRET = "development-only-change-me-32-bytes"


class Settings(BaseSettings):
    database_url: str = "sqlite:///./foodtaste.db"
    environment: str = "development"
    clinical_features_enabled: bool = False
    image_retention_hours: int = 24
    image_purge_interval_seconds: int = 3600
    auth_secret: str = DEVELOPMENT_AUTH_SECRET
    auth_token_minutes: int = 60 * 24 * 7
    open_food_facts_enabled: bool = True
    provider_timeout_seconds: float = 4.0
    # Image models are not barcode lookups, and they fail differently.
    # `provider_timeout_seconds` is sized for a small JSON fetch. A healthy
    # recognition call answers in under a second to a few seconds, but the
    # model sheds load unevenly and some calls stall indefinitely. So this is a
    # per-attempt deadline, short enough to cut a stall early, paired with
    # retries rather than one long wait. The mobile client allows 30s for
    # upload plus recognition; attempts x deadline + backoff must fit what is
    # left of that once the image has arrived.
    vision_timeout_seconds: float = 7.0
    vision_max_attempts: int = 3
    vision_retry_backoff_seconds: float = 0.8
    vision_budget_seconds: float = 25.0
    vision_provider: Literal["fixture", "huggingface", "gemini"] = "fixture"
    huggingface_token: str | None = None
    huggingface_vision_model: str = "google/vit-base-patch16-224"
    gemini_api_key: str | None = None
    gemini_vision_model: str = "gemini-3.1-flash-lite"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="FOODTASTE_", extra="ignore")

    @model_validator(mode="after")
    def require_production_auth_secret(self) -> "Settings":
        if self.environment != "development" and self.auth_secret == DEVELOPMENT_AUTH_SECRET:
            raise ValueError("FOODTASTE_AUTH_SECRET must be configured outside development")
        if self.vision_provider == "huggingface" and not self.huggingface_token:
            raise ValueError("FOODTASTE_HUGGINGFACE_TOKEN is required for Hugging Face vision")
        if self.vision_provider == "gemini" and not self.gemini_api_key:
            raise ValueError("FOODTASTE_GEMINI_API_KEY is required for Gemini vision")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
