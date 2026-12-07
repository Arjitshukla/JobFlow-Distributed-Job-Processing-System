import asyncio
import logging
from arq.connections import RedisSettings
from app.core.config import settings
from app.db.database import AsyncSessionLocal
from app.models.job import Job


logger = logging.getLogger(__name__)


async def process_job(ctx, job_id: int):
    """Process a queued job and update its database status."""

    async with AsyncSessionLocal() as db:
        job = await db.get(Job, job_id)

        if job is None:
            return
        logger.info("Job processing started | job_id=%s", job_id)
        try:
            # Mark the job as currently processing.
            job.status = "PROCESSING"
            await db.commit()

            # Simulate a time-consuming background task.
            await asyncio.sleep(5)

            # Mark the job as successfully completed.
            job.status = "COMPLETED"
            await db.commit()
            logger.info(
            "Job processing completed | job_id=%s",
            job_id,
        )

        except Exception:
            job.status = "FAILED"
            await db.commit()
            logger.exception(
            "Job processing failed | job_id=%s",
            job_id,
        )
            raise


class WorkerSettings:
    functions = [process_job]
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    max_tries = 3