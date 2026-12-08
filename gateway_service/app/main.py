
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

from app.api.routes import router
from app.api.auth import router as auth_router
from app.middleware.request_tracking import RequestTrackingMiddleware
from app.core.errors import GatewayException, create_error_response
from app.core.logging_config import configure_logging
from app.core.tracing import configure_tracing


# Configure structured logging.
configure_logging("gateway-service")

# Configure OpenTelemetry tracing.
configure_tracing("gateway-service")

# Automatically trace outgoing HTTPX requests.
HTTPXClientInstrumentor().instrument()

app = FastAPI(
    title="JobFlow Gateway Service",
    description="Public API Gateway for JobFlow.",
    version="1.0.0"
)



@app.exception_handler(GatewayException)
async def gateway_exception_handler(
    request: Request,
    exc: GatewayException
):
    """Convert Gateway exceptions into standard JSON responses."""
    # Get the request ID generated or preserved by middleware.
    request_id = request.state.request_id
    return JSONResponse(
        status_code=exc.status_code,
        content=create_error_response(
            code=exc.error_code,
            message=exc.error_message,
            request_id=request_id
        )
    )



# Register public job endpoints.
app.include_router(auth_router) 
app.include_router(router)


# Add request tracking middleware to generate or preserve request tracking IDs[correlation id and request id].
app.add_middleware(RequestTrackingMiddleware)

# Automatically create spans for incoming FastAPI requests.
FastAPIInstrumentor.instrument_app(app)

@app.get("/health")
async def health_check():
    """Check whether the Gateway Service is running."""
    return {"status": "healthy"}


@app.get("/ready")
async def readiness_check():
    """Check whether the Gateway Service is ready."""
    return {"status": "ready"}