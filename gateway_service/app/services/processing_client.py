import httpx
from app.core.config import settings
from app.schemas.job import JobCreateRequest, JobResponse
from app.core.errors import GatewayException



# 1. Add this helper function here
def handle_processing_error(response: httpx.Response) -> None:
    """Map Processing Service errors to public Gateway errors."""

    if response.status_code == 404:
        raise GatewayException(
            status_code=404,
            code="JOB_NOT_FOUND",
            message="Job not found"
        )

    if response.status_code >= 500:
        raise GatewayException(
            status_code=502,
            code="PROCESSING_SERVICE_ERROR",
            message="Processing Service is unavailable"
        )

    if response.is_error:
        raise GatewayException(
            status_code=502,
            code="PROCESSING_REQUEST_FAILED",
            message="Processing Service request failed"
        )


async def create_processing_job(
    payload: JobCreateRequest,
    headers: dict[str, str] | None = None
) -> JobResponse:
    """Send job creation request to Processing Service."""

    request_headers = {
        **(headers or {}),
        "X-Internal-Secret": settings.internal_service_secret
    }

    async with httpx.AsyncClient(
        timeout=settings.processing_service_timeout
    ) as client:

        response = await client.post(
            f"{settings.processing_service_url}/internal/v1/jobs",
            json=payload.model_dump(),
            headers=request_headers
        )

        handle_processing_error(response)

        return JobResponse.model_validate(response.json())





async def get_processing_job(job_id: int,headers: dict[str, str] | None = None) -> JobResponse:
    """Fetch job details from Processing Service."""
    # Add internal authentication secret to existing tracking headers.

    request_headers = {
        **(headers or {}),
        "X-Internal-Secret": settings.internal_service_secret
    }
    async with httpx.AsyncClient(
        timeout=settings.processing_service_timeout
    ) as client:

        response = await client.get(
            f"{settings.processing_service_url}/internal/v1/jobs/{job_id}",
            headers=request_headers
        )

        handle_processing_error(response)

        return JobResponse.model_validate(response.json())




