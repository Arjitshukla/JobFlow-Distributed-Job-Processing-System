from fastapi import FastAPI,Request
from app.api.routes import router
from app.api.auth import router as auth_router
from app.middleware.request_tracking import RequestTrackingMiddleware
from fastapi.responses import JSONResponse
from app.core.errors import GatewayException, create_error_response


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


@app.get("/health")
async def health_check():
    """Check whether the Gateway Service is running."""

    return {"status": "healthy"}


@app.get("/ready")
async def readiness_check():
    """Check whether the Gateway Service is ready."""

    return {"status": "ready"}