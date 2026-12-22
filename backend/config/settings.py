from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Nova Personal AI Assistant"
    environment: str = "development"
    database_url: str = "sqlite:///./database/assistant.db"
    cors_origins: list[str] = ["http://localhost:5500", "http://127.0.0.1:5500", "http://localhost:3000"]
    ai_provider: str = "mock"
    ai_api_key: str | None = None
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    max_message_length: int = 4000

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
