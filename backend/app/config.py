"""Settings that change between computers. They come from the .env file."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "sqlite:///./cost_runner.db"
    secret_key: str = Field(min_length=32)  # the app refuses to start without one
    token_minutes: int = 60


settings = Settings()
