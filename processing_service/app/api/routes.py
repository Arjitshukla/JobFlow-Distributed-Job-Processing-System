
import logging
import time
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

# OpenTelemetry imports
from opentelemetry import trace, propagate


logger = logging.getLogger(__name__)

# Get tracer for ARQ operations.
tracer = trace.get_tracer(__name__)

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
    """Create a job and persist it in PostgreSQL."""

    start_time = time.perf_counter()

    # Check whether this idempotency key was already used.
    result = await db.execute(
        select(Job).where(Job.idempotency_key == idempotency_key)
    )
    existing_job = result.scalar_one_or_none()

    if existing_job:
        # Reject reuse of the same key with a different payload.
        if (
            existing_job.name != payload.name
            or existing_job.job_type != payload.job_type
            or existing_job.priority != payload.priority
        ):
            logger.warning(
                "idempotency_conflict",
                extra={
                    "event": "idempotency_conflict",
                    "request_id": request_id,
                    "correlation_id": correlation_id,
                    "job_id": existing_job.id,
                    "status": "CONFLICT",
                },
            )

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency key already used with a different payload",
            )

        # Return the original job for the same key and payload.
        logger.info(
            "idempotency_replay",
            extra={
                "event": "idempotency_replay",
                "request_id": request_id,
                "correlation_id": correlation_id,
                "job_id": existing_job.id,
                "status": existing_job.status,
            },
        )

        return existing_job

    job = Job(
        name=payload.name,
        job_type=payload.job_type,
        priority=payload.priority,
        status="CREATED",
        idempotency_key=idempotency_key
    )

    db.add(job)

    # Save the job with CREATED status.
    await db.commit()
    await db.refresh(job)

    # Mark the job as QUEUED before sending it to ARQ.
    job.status = "QUEUED"
    await db.commit()

    redis = await create_pool(
        RedisSettings.from_dsn(settings.redis_url)
    )

    try:
        # Create a span for the ARQ enqueue operation.
        with tracer.start_as_current_span("arq.enqueue_job") as span:

            span.set_attribute("job.id", job.id)

            # Inject current trace context for the worker.
            trace_context = {}
            propagate.inject(trace_context)

            await redis.enqueue_job(
                "process_job",
                job.id,
                request_id,
                correlation_id,
                trace_context,
            )

    except Exception:
        # Restore CREATED status if enqueueing fails.
        job.status = "CREATED"
        await db.commit()

        logger.exception(
            "job_enqueue_failed",
            extra={
                "event": "job_enqueue_failed",
                "request_id": request_id,
                "correlation_id": correlation_id,
                "job_id": job.id,
                "status": "CREATED",
            },
        )
        raise

    finally:
        await redis.aclose()

    await db.refresh(job)

    duration_ms = round(
        (time.perf_counter() - start_time) * 1000, 2
    )

    logger.info(
        "job_created",
        extra={
            "event": "job_created",
            "request_id": request_id,
            "correlation_id": correlation_id,
            "job_id": job.id,
            "duration_ms": duration_ms,
            "status": job.status,
        },
    )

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

    result = await db.execute(
        select(Job).where(Job.id == job_id)
    )

    job = result.scalar_one_or_none()

    if job is None:
        logger.warning(
            "job_not_found",
            extra={
                "event": "job_not_found",
                "request_id": request_id,
                "correlation_id": correlation_id,
                "job_id": job_id,
                "status": "NOT_FOUND",
            },
        )

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    logger.info(
        "job_retrieved",
        extra={
            "event": "job_retrieved",
            "request_id": request_id,
            "correlation_id": correlation_id,
            "job_id": job.id,
            "status": job.status,
        },
    )

    return job
