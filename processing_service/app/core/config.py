from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Locate the Processing Service's .env file.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    # Shared secret used to authenticate Gateway requests.
    internal_service_secret: str
    # Async PostgreSQL connection URL.
    database_url: str
    redis_url: str 

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        extra="ignore"
    )

print("ENV FILE PATH:", ENV_FILE)
print("ENV FILE EXISTS:", ENV_FILE.exists())
settings = Settings()
print("REDIS URL LOADED:", bool(settings.redis_url))
