from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    database_url: str = "postgresql://qualityops:qualityops_secret@localhost:5432/qualityops_db"
    openai_api_key: str = ""
    app_env: str = "development"
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def use_ai_evaluator(self) -> bool:
        """True only if an OpenAI API key is present."""
        return bool(self.openai_api_key and self.openai_api_key.strip())


@lru_cache()
def get_settings() -> Settings:
    return Settings()
