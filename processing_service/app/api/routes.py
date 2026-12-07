from fastapi import APIRouter, status, HTTPException, Header, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.job import JobCreateRequest, JobResponse
from app.dependencies.auth import verify_internal_service
from app.db.database import get_db
from app.models.job import Job
from arq import create_pool
from arq.connections import RedisSettings
from app.core.config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/internal/v1/jobs",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_internal_service)]
)
async def create_job(
    payload: JobCreateRequest,
    db: AsyncSession = Depends(get_db),
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    correlation_id: str | None = Header(default=None, alias="X-Correlation-ID"),
    request_id: str | None = Header(default=None, alias="X-Request-ID"),
):
    """Create and persist a job in PostgreSQL."""

    # Log tracking IDs to trace requests across services.
    logger.info(
    "Creating job | correlation_id=%s | request_id=%s",
    correlation_id,
    request_id,
)
    # Check whether this idempotency key was already used.
    result = await db.execute(
        select(Job).where(Job.idempotency_key == idempotency_key)
    )
    existing_job = result.scalar_one_or_none()

    if existing_job:
        # Same key with a different payload is not allowed.
        if (
            existing_job.name != payload.name
            or existing_job.job_type != payload.job_type
            or existing_job.priority != payload.priority
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency key already used with a different payload",
            )

        # Same key and same payload: return the original job.
        return existing_job


    job = Job(
        name=payload.name,
        job_type=payload.job_type,
        priority=payload.priority,
        status="CREATED",
        idempotency_key=idempotency_key
    )

    db.add(job)
    # First save the job with CREATED status.
    await db.commit()
    await db.refresh(job)

    # Mark the job as QUEUED before sending it to ARQ.
    # This avoids overwriting PROCESSING if the worker starts immediately.
    job.status = "QUEUED"
    await db.commit()

    redis = await create_pool(
        RedisSettings.from_dsn(settings.redis_url)
    )

    try:
        await redis.enqueue_job("process_job", job.id)

    except Exception:
        # If enqueueing fails, restore the CREATED status.
        job.status = "CREATED"
        await db.commit()
        raise

    finally:
        await redis.aclose()

    await db.refresh(job)
    return job


@router.get(
    "/internal/v1/jobs/{job_id}",
    response_model=JobResponse,
    dependencies=[Depends(verify_internal_service)]
)
async def get_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
    correlation_id: str | None = Header(default=None, alias="X-Correlation-ID"),
    request_id: str | None = Header(default=None, alias="X-Request-ID"),
):
    """Retrieve a job from PostgreSQL."""

    logger.info(
    "Fetching job | job_id=%s | correlation_id=%s | request_id=%s",
    job_id,
    correlation_id,
    request_id,
)

    result = await db.execute(
        select(Job).where(Job.id == job_id)
    )
    job = result.scalar_one_or_none()

    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    return job