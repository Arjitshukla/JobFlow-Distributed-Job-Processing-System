from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job


async def get_by_id(
    db: AsyncSession,
    job_id: int,
) -> Job | None:
    """Fetch a job using its primary key."""

    result = await db.execute(select(Job).where(Job.id == job_id))

    return result.scalar_one_or_none()


async def get_by_idempotency_key(
    db: AsyncSession,
    idempotency_key: str,
) -> Job | None:
    """Fetch a job using its idempotency key."""

    result = await db.execute(select(Job).where(Job.idempotency_key == idempotency_key))

    return result.scalar_one_or_none()


async def create_job(
    db: AsyncSession,
    *,
    name: str,
    job_type: str,
    priority: str,
    idempotency_key: str,
) -> Job:
    """Add a new job to the database session."""

    job = Job(
        name=name,
        job_type=job_type,
        priority=priority,
        status="CREATED",
        idempotency_key=idempotency_key,
    )

    db.add(job)

    # Flush assigns the database-generated ID.
    # Transaction commit is handled by the service layer.
    await db.flush()

    return job


async def update_status(
    db: AsyncSession,
    job: Job,
    new_status: str,
) -> Job:
    """Update the status of an existing job."""

    job.status = new_status

    await db.flush()

    return job
