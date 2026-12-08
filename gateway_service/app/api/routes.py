import logging
from fastapi import APIRouter, Depends, status, Request, Header
from app.schemas.job import JobCreateRequest, JobResponse
from app.dependencies.auth import get_current_user
from app.services.processing_client import (
    create_processing_job,
    get_processing_job,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/jobs", tags=["Jobs"])



@router.post(
    "",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_job(
    payload: JobCreateRequest,
    request: Request,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    current_user: dict = Depends(get_current_user),
):
    """Create a job and forward tracking IDs to Processing Service."""

    tracking_headers = {
        "X-Correlation-ID": request.state.correlation_id,
        "X-Request-ID": request.state.request_id,
        "Idempotency-Key": idempotency_key
    }

    job = await create_processing_job(
        payload,
        headers=tracking_headers
    )

    logger.info(
        "job_created",
        extra={
            "event": "job_created",
            "request_id": request.state.request_id,
            "correlation_id": request.state.correlation_id,
            "job_id": job.id,
            "status": job.status,
        },
    )

    return job



@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Retrieve a job and forward tracking IDs to Processing Service."""

    tracking_headers = {
        "X-Correlation-ID": request.state.correlation_id,
        "X-Request-ID": request.state.request_id
    }

    return await get_processing_job(
        job_id,
        headers=tracking_headers
    )
