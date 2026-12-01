"""Configuration de l'application, lue dans l'environnement ou le fichier .env."""

import secrets
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def _random_secret() -> SecretStr:
    return SecretStr(secrets.token_urlsafe(48))


class Settings(BaseSettings):
    # Le préfixe évite les collisions avec d'autres variables du poste.
    model_config = SettingsConfigDict(
        env_prefix="COLLAB_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    database_url: str = "sqlite:///./collab.db"
    secret_key: SecretStr = Field(default_factory=_random_secret, min_length=32)
    access_token_expire_minutes: int = Field(default=60, ge=1)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @property
    def uses_ephemeral_secret(self) -> bool:
        return "secret_key" not in self.model_fields_set


@lru_cache
def get_settings() -> Settings:
    return Settings()
