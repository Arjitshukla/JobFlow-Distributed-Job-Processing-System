import logging
import time

from arq import create_pool
from arq.connections import RedisSettings
from opentelemetry import propagate, trace
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.job import Job
from app.repositories import job_repository
from app.schemas.job import JobCreateRequest

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


async def create_job_service(
    db: AsyncSession,
    payload: JobCreateRequest,
    idempotency_key: str,
    request_id: str,
    correlation_id: str,
) -> Job:
    """Create a job and enqueue it for background processing."""

    start_time = time.perf_counter()
    redis = None

    # Check whether this idempotency key was already used.
    existing_job = await job_repository.get_by_idempotency_key(db, idempotency_key)

    if existing_job:
        same_payload = (
            existing_job.name == payload.name
            and existing_job.job_type == payload.job_type
            and existing_job.priority == payload.priority
        )

        if not same_payload:
            logger.warning(
                "Idempotency key reused with different payload",
                extra={"request_id": request_id},
            )
            raise ValueError("IDEMPOTENCY_CONFLICT")

        logger.info(
            "Returning existing job",
            extra={"job_id": existing_job.id, "request_id": request_id},
        )
        return existing_job

    try:
        # Create the job in the database.
        job = await job_repository.create_job(
            db,
            name=payload.name,
            job_type=payload.job_type,
            priority=payload.priority,
            idempotency_key=idempotency_key,
        )

        await db.commit()
        await db.refresh(job)

        # Mark the job as queued.
        await job_repository.update_status(db, job, "QUEUED")
        await db.commit()

        # Connect to Redis and enqueue the background job.
        redis = await create_pool(RedisSettings.from_dsn(settings.redis_url))

        with tracer.start_as_current_span("arq.enqueue_job") as span:
            span.set_attribute("job.id", job.id)

            trace_context = {}
            propagate.inject(trace_context)

            await redis.enqueue_job(
                "process_job",
                job.id,
                request_id,
                correlation_id,
                trace_context,
            )

        await db.refresh(job)

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        logger.info(
            "Job enqueued successfully",
            extra={
                "job_id": job.id,
                "request_id": request_id,
                "correlation_id": correlation_id,
                "duration_ms": duration_ms,
                "status": job.status,
            },
        )

        return job

    except Exception:
        # Restore CREATED status if enqueueing fails.
        if "job" in locals():
            job.status = "CREATED"
            await db.commit()

        logger.exception(
            "Job creation or enqueueing failed",
            extra={"request_id": request_id},
        )
        raise

    finally:
        if redis is not None:
            await redis.aclose()


async def get_job_service(
    db: AsyncSession,
    job_id: int,
) -> Job | None:
    """Fetch a job by its ID."""
    return await job_repository.get_by_id(db, job_id)
