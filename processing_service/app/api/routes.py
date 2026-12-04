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

    job = Job(
        name=payload.name,
        job_type=payload.job_type,
        priority=payload.priority,
        status="CREATED",
    )

    db.add(job)
    await db.commit()
    job.status = "QUEUED"
    await db.commit()
    await db.refresh(job)
    # Connect to Redis and enqueue the background job.
    redis = await create_pool(
        RedisSettings.from_dsn(settings.redis_url)
    )

    try:
        await redis.enqueue_job("process_job", job.id)
    finally:
        await redis.aclose()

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