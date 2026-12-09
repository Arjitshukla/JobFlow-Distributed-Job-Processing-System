import logging
import time

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.dependencies.auth import verify_internal_service
from app.schemas.job import JobCreateRequest, JobResponse
from app.services import job_service

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/internal/v1/jobs",
    tags=["Internal Jobs"],
)


@router.post(
    "",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_job(
    payload: JobCreateRequest,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(verify_internal_service),
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
    ),
    request_id: str = Header(
        default="unknown",
        alias="X-Request-ID",
    ),
    correlation_id: str = Header(
        default="unknown",
        alias="X-Correlation-ID",
    ),
):
    """Create a job and enqueue it for background processing."""

    start_time = time.perf_counter()

    try:
        job = await job_service.create_job_service(
            db=db,
            payload=payload,
            idempotency_key=idempotency_key,
            request_id=request_id,
            correlation_id=correlation_id,
        )

        return job

    except ValueError as exc:
        if str(exc) == "IDEMPOTENCY_CONFLICT":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency key already used with a different payload",
            ) from exc
        raise

    except Exception as exc:
        logger.exception(
            "Failed to create job",
            extra={"request_id": request_id},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create job",
        ) from exc

    finally:
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        logger.info(
            "Create job request completed",
            extra={
                "request_id": request_id,
                "correlation_id": correlation_id,
                "duration_ms": duration_ms,
            },
        )


@router.get(
    "/{job_id}",
    response_model=JobResponse,
)
async def get_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(verify_internal_service),
):
    """Fetch a job using its ID."""

    job = await job_service.get_job_service(
        db=db,
        job_id=job_id,
    )

    if job is None:
        logger.warning("Job not found", extra={"job_id": job_id})
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    return job
