from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./foodtaste.db"
    environment: str = "development"
    clinical_features_enabled: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_prefix="FOODTASTE_", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
