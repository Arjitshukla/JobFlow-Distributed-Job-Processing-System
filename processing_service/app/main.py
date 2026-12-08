from fastapi import FastAPI, HTTPException, status
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from app.api.routes import router
from app.core.logging_config import configure_logging
from app.core.tracing import configure_tracing
from sqlalchemy import text
from arq import create_pool
from arq.connections import RedisSettings
from app.db.database import engine
from app.core.config import settings
from redis.exceptions import RedisError
from sqlalchemy.exc import SQLAlchemyError


# Initialize application-wide logging.
configure_logging("processing-service")

# Configure OpenTelemetry tracing.
configure_tracing("processing-service")

app = FastAPI(
    title="JobFlow Processing Service",
    description="Internal service responsible for job processing.",
    version="1.0.0"
)

# Register internal job routes.
app.include_router(router)

# Automatically create spans for incoming FastAPI requests.
FastAPIInstrumentor.instrument_app(app)


@app.get("/health")
async def health_check():
    """Check whether the service is running."""
    return {"status": "healthy"}


@app.get("/ready")
async def readiness_check():
    """Check PostgreSQL and Redis connectivity."""

    redis = None

    try:
        # Verify PostgreSQL connectivity.
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1")

            )

        # Verify Redis connectivity.
        redis = await create_pool(
            RedisSettings.from_dsn(settings.redis_url)
        )

        await redis.ping()

        return {
            "status": "ready",
            "dependencies": {
                "postgresql": "connected",
                "redis": "connected"
            }
        }

    except (SQLAlchemyError, RedisError, OSError, TimeoutError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Required dependencies are unavailable"
        )

    finally:
        if redis is not None:
            await redis.aclose()