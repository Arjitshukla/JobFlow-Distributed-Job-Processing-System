
from uuid import uuid4

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


class RequestTrackingMiddleware(BaseHTTPMiddleware):
    """Track request IDs across Gateway and downstream services."""

    async def dispatch(self, request: Request, call_next):
        # Preserve incoming IDs or generate new unique IDs.
        correlation_id = (
            request.headers.get("X-Correlation-ID") or str(uuid4())
        )
        request_id = (
            request.headers.get("X-Request-ID") or str(uuid4())
        )

        request.state.correlation_id = correlation_id
        request.state.request_id = request_id

        response = await call_next(request)

        # Include tracking IDs in the Gateway response.
        response.headers["X-Correlation-ID"] = correlation_id
        response.headers["X-Request-ID"] = request_id

        return response
