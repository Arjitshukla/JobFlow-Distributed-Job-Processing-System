import asyncio
import logging
import httpx
from app.core.config import settings
from app.schemas.job import JobCreateRequest, JobResponse
from app.core.errors import GatewayException


logger = logging.getLogger(__name__)

# Configure connection and overall request timeouts.
TIMEOUT = httpx.Timeout(
    timeout=5.0,
    connect=2.0
)

# Maximum number of attempts for safe GET requests.
MAX_RETRIES = 3


def handle_processing_error(response: httpx.Response) -> None:
    """Map Processing Service HTTP errors to public Gateway errors."""

    if response.status_code == 404:
        raise GatewayException(
            status_code=404,
            code="JOB_NOT_FOUND",
            message="Job not found"
        )

    if response.status_code == 401:
        raise GatewayException(
            status_code=401,
            code="INVALID_INTERNAL_CREDENTIAL",
            message="Processing Service authentication failed"
        )

    if response.status_code >= 500:
        raise GatewayException(
            status_code=502,
            code="PROCESSING_SERVICE_UNAVAILABLE",
            message="Processing Service is unavailable"
        )
    if response.status_code == 409:
        raise GatewayException(
            status_code=409,
            code="IDEMPOTENCY_KEY_CONFLICT",
            message="Idempotency key already used with a different payload"
        )

    if response.is_error:
        raise GatewayException(
            status_code=502,
            code="PROCESSING_REQUEST_FAILED",
            message="Processing Service request failed"
        )


async def make_get_request_with_retry(
    url: str,
    headers: dict[str, str]
) -> httpx.Response:
    """
    Retry safe GET requests when a connection or server error occurs.

    POST requests are intentionally excluded to avoid duplicate job creation.
    """

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT) as client:
                response = await client.get(
                    url,
                    headers=headers
                )

            # Retry temporary server errors only.
            if response.status_code >= 500 and attempt < MAX_RETRIES:
                logger.warning(
                    "Processing Service returned %s. Retry attempt %s",
                    response.status_code,
                    attempt
                )
                await asyncio.sleep(0.5 * attempt)
                continue

            return response

        except (httpx.TimeoutException, httpx.ConnectError) as exc:
            if attempt == MAX_RETRIES:
                raise exc

            logger.warning(
                "Processing Service connection failed. Retry attempt %s",
                attempt
            )
            await asyncio.sleep(0.5 * attempt)

    raise RuntimeError("GET request failed after maximum retry attempts")


async def create_processing_job(
    payload: JobCreateRequest,
    headers: dict[str, str] | None = None
) -> JobResponse:
    """Create a job through the Processing Service."""

    request_headers = {
        **(headers or {}),
        "X-Internal-Secret": settings.internal_service_secret
    }

    # Do not blindly retry POST requests because they can create duplicates.
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(
                f"{settings.processing_service_url}/internal/v1/jobs",
                json=payload.model_dump(),
                headers=request_headers
            )

    except httpx.TimeoutException as exc:
        raise GatewayException(
            status_code=504,
            code="PROCESSING_SERVICE_TIMEOUT",
            message="Processing service did not respond in time."
        ) from exc

    except httpx.RequestError as exc:
        raise GatewayException(
            status_code=502,
            code="PROCESSING_SERVICE_UNAVAILABLE",
            message="Processing Service is unavailable"
        ) from exc

    handle_processing_error(response)

    return JobResponse.model_validate(response.json())


async def get_processing_job(
    job_id: int,
    headers: dict[str, str] | None = None
) -> JobResponse:
    """Fetch a job using safe GET retries."""

    request_headers = {
        **(headers or {}),
        "X-Internal-Secret": settings.internal_service_secret
    }

    url = (
        f"{settings.processing_service_url}"
        f"/internal/v1/jobs/{job_id}"
    )

    try:
        response = await make_get_request_with_retry(
            url=url,
            headers=request_headers
        )

    except httpx.TimeoutException as exc:
        raise GatewayException(
            status_code=504,
            code="PROCESSING_SERVICE_TIMEOUT",
            message="Processing service did not respond in time."
        ) from exc

    except httpx.RequestError as exc:
        raise GatewayException(
            status_code=502,
            code="PROCESSING_SERVICE_UNAVAILABLE",
            message="Processing Service is unavailable"
        ) from exc

    handle_processing_error(response)

    return JobResponse.model_validate(response.json())
