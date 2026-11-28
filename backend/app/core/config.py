from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = ROOT.parent
DATASET_DIR = PROJECT_ROOT / "datasets"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"), env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "IELTS 6.0 Master AI"
    api_prefix: str = "/api/v1"
    environment: str = "development"
    database_url: str = f"sqlite:///{(ROOT / 'data' / 'ielts.db').as_posix()}"
    secret_key: str | None = None
    access_token_expire_minutes: int = 60 * 24 * 7
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    rate_limit_per_minute: int = 120
    log_level: str = "INFO"

    llm_provider: str = "auto"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str | None = None
    stt_provider: str = "mock"
    tts_provider: str = "browser"

    @property
    def secret(self) -> str:
        if self.secret_key:
            return self.secret_key
        # Development-only ephemeral fallback. Never used when SECRET_KEY is configured.
        if not hasattr(self, "_ephemeral_secret"):
            object.__setattr__(self, "_ephemeral_secret", os.urandom(32).hex())
            print(
                "WARNING: SECRET_KEY is not set; using an ephemeral development key. "
                "Sessions will not survive a restart. Set SECRET_KEY in production."
            )
        return self._ephemeral_secret

    @property
    def allowed_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
