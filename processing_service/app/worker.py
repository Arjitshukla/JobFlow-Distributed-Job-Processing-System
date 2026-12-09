import asyncio
import logging
import time
from typing import ClassVar

from arq.connections import RedisSettings
from opentelemetry import propagate, trace

from app.core.config import settings
from app.core.logging_config import configure_logging
from app.core.tracing import configure_tracing
from app.db.database import AsyncSessionLocal
from app.models.job import Job

# Configure JSON logging for the separate ARQ worker process.
configure_logging("processing-service")

# Configure OpenTelemetry for the worker process.
configure_tracing("jobflow-worker")

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


async def process_job(
    ctx,
    job_id: int,
    request_id: str | None = None,
    correlation_id: str | None = None,
    trace_context: dict | None = None,
):
    """Process a job asynchronously using ARQ."""

    # Extract the parent trace context received from Processing Service.
    parent_context = propagate.extract(trace_context or {})

    # Create a worker span connected to the enqueue span.
    with tracer.start_as_current_span(
        "arq.worker.process_job",
        context=parent_context,
    ) as span:
        span.set_attribute("job.id", job_id)

        start_time = time.perf_counter()

        async with AsyncSessionLocal() as db:
            job = await db.get(Job, job_id)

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
                return

            logger.info(
                "job_processing_started",
                extra={
                    "event": "job_processing_started",
                    "request_id": request_id,
                    "correlation_id": correlation_id,
                    "job_id": job_id,
                    "status": "PROCESSING",
                },
            )

            try:
                job.status = "PROCESSING"
                await db.commit()

                # Simulate background job processing.
                await asyncio.sleep(5)

                job.status = "COMPLETED"
                await db.commit()

                duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

                logger.info(
                    "job_completed",
                    extra={
                        "event": "job_completed",
                        "request_id": request_id,
                        "correlation_id": correlation_id,
                        "job_id": job_id,
                        "duration_ms": duration_ms,
                        "status": "COMPLETED",
                    },
                )

            except Exception:
                job.status = "FAILED"
                await db.commit()

                duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

                logger.exception(
                    "job_processing_failed",
                    extra={
                        "event": "job_processing_failed",
                        "request_id": request_id,
                        "correlation_id": correlation_id,
                        "job_id": job_id,
                        "duration_ms": duration_ms,
                        "status": "FAILED",
                    },
                )

                raise


# class WorkerSettings:
#     functions = [process_job]
#     redis_settings = RedisSettings.from_dsn(settings.redis_url)
class WorkerSettings:
    functions: ClassVar[list] = [process_job]
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
