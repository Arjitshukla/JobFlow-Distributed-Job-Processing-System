
import logging
import time
from uuid import uuid4

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class RequestTrackingMiddleware(BaseHTTPMiddleware):
    """Track request IDs and log request details."""

    async def dispatch(self, request: Request, call_next):
        start_time = time.perf_counter()

        # Preserve incoming IDs or generate new unique IDs.
        correlation_id = (
            request.headers.get("X-Correlation-ID") or str(uuid4())
        )
        request_id = (
            request.headers.get("X-Request-ID") or str(uuid4())
        )

        request.state.correlation_id = correlation_id
        request.state.request_id = request_id

        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code

            # Include tracking IDs in the Gateway response.
            response.headers["X-Correlation-ID"] = correlation_id
            response.headers["X-Request-ID"] = request_id

            return response

        finally:
            duration_ms = round(
                (time.perf_counter() - start_time) * 1000, 2
            )

            logger.info(
                "request_completed",
                extra={
                    "event": "request_completed",
                    "request_id": request_id,
                    "correlation_id": correlation_id,
                    "duration_ms": duration_ms,
                    "status": status_code,
                },
            )
