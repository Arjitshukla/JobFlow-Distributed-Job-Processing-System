import os
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

# Select configuration file based on the active environment.
ENVIRONMENT = os.getenv("ENVIRONMENT", "local")

ENV_FILE = Path(__file__).resolve().parents[2] / f".env.{ENVIRONMENT}"


class Settings(BaseSettings):
    # Shared secret used to authenticate Gateway requests.
    internal_service_secret: str
    # Async PostgreSQL connection URL.
    database_url: str
    redis_url: str
    environment: Literal["local", "test", "production"] = "local"

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")


print("ENV FILE PATH:", ENV_FILE)
print("ENV FILE EXISTS:", ENV_FILE.exists())
settings = Settings()
print("REDIS URL LOADED:", bool(settings.redis_url))
