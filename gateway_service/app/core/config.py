from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Manage Gateway Service configuration."""

    processing_service_url: str = "http://127.0.0.1:8001"
    processing_service_timeout: float = 5.0

    # JWT settings used to verify incoming access tokens.
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    
    # Shared secret used for Gateway-to-Processing authentication.
    internal_service_secret: str


    
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
