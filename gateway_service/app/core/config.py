import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENVIRONMENT = os.getenv("ENVIRONMENT", "local")

ENV_FILE = Path(__file__).resolve().parents[2] / f".env.{ENVIRONMENT}"


class Settings(BaseSettings):
    """Manage Gateway Service configuration."""

    environment: str = "local"

    processing_service_url: str = "http://127.0.0.1:8001"
    processing_service_timeout: float = 5.0

    # JWT settings used to verify incoming access tokens.
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"

    # Shared secret used for Gateway-to-Processing authentication.
    internal_service_secret: str

    # Select configuration file based on the active environment.

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")


settings = Settings()
