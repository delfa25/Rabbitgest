from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_SECRET = "dev-only-change-me"  # noqa: S105


class Settings(BaseSettings):
    """Configuration 12-factor : tout vient des variables d'environnement."""

    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    env: str = "dev"  # dev | homelab | cloud
    database_url: str = "postgresql+psycopg://cuni:cuni@localhost:5432/cuniculture"
    secret_key: str = _DEV_SECRET
    cors_origins: list[str] = ["http://localhost:5173"]
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    registration_open: bool = True  # False = plus de nouvelles inscriptions

    @model_validator(mode="after")
    def _refuse_default_secret_outside_dev(self) -> "Settings":
        if self.env != "dev" and self.secret_key == _DEV_SECRET:
            raise ValueError("SECRET_KEY doit être défini hors environnement dev")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
