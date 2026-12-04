from fastapi import FastAPI
from app.api.routes import router
from app.core.logging_config import setup_logging


# Initialize application-wide logging.
setup_logging()

app = FastAPI(
    title="JobFlow Processing Service",
    description="Internal service responsible for job processing.",
    version="1.0.0"
)
# Register internal job routes.
app.include_router(router)


@app.get("/health")
async def health_check():
    """Check whether the service is running."""
    return {"status": "healthy"}


@app.get("/ready")
async def readiness_check():
    """Check whether the service is ready to receive requests."""
    return {"status": "ready"}
