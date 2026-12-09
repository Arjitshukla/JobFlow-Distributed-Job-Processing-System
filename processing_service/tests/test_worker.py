from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from app import worker


@pytest.mark.asyncio
async def test_worker_changes_job_status_to_completed(monkeypatch):
    """Verify worker successfully changes job status to COMPLETED."""

    # Create a fake job.
    fake_job = SimpleNamespace(id=101, status="QUEUED")

    # Mock database methods.
    mock_db = AsyncMock()
    mock_db.get.return_value = fake_job

    # Create an async context manager for the database session.
    mock_session = MagicMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_db)
    mock_session.__aexit__ = AsyncMock(return_value=None)

    # AsyncSessionLocal() returns the context manager directly.
    mock_session_factory = MagicMock(return_value=mock_session)

    monkeypatch.setattr(worker, "AsyncSessionLocal", mock_session_factory)

    # Skip the actual 5-second processing delay.
    mock_sleep = AsyncMock()

    monkeypatch.setattr(worker.asyncio, "sleep", mock_sleep)

    # Execute worker.
    await worker.process_job(
        ctx={},
        job_id=101,
        request_id="test-request-101",
        correlation_id="test-correlation-101",
        trace_context={},
    )

    # Verify job retrieval.
    mock_db.get.assert_awaited_once_with(worker.Job, 101)

    # Verify final status.
    assert fake_job.status == "COMPLETED"

    # Verify PROCESSING and COMPLETED commits.
    assert mock_db.commit.await_count == 2

    # Verify sleep was mocked.
    mock_sleep.assert_awaited_once_with(5)


@pytest.mark.asyncio
async def test_worker_changes_job_status_to_failed(monkeypatch):
    """Verify worker changes job status to FAILED when processing fails."""

    fake_job = SimpleNamespace(id=102, status="QUEUED")

    mock_db = AsyncMock()
    mock_db.get.return_value = fake_job

    mock_session = MagicMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_db)
    mock_session.__aexit__ = AsyncMock(return_value=None)

    mock_session_factory = MagicMock(return_value=mock_session)

    monkeypatch.setattr(worker, "AsyncSessionLocal", mock_session_factory)

    # Simulate a processing failure.
    mock_sleep = AsyncMock(side_effect=RuntimeError("Simulated processing failure"))

    monkeypatch.setattr(worker.asyncio, "sleep", mock_sleep)

    # Worker should re-raise the processing exception.
    with pytest.raises(RuntimeError, match="Simulated processing failure"):
        await worker.process_job(
            ctx={},
            job_id=102,
            request_id="test-request-102",
            correlation_id="test-correlation-102",
            trace_context={},
        )

    # Verify final job status.
    assert fake_job.status == "FAILED"

    # PROCESSING commit + FAILED commit.
    assert mock_db.commit.await_count == 2

    mock_sleep.assert_awaited_once_with(5)
