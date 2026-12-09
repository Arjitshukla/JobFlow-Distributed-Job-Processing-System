from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from app.db.database import get_db
from app.dependencies.auth import verify_internal_service
from app.main import app
from fastapi.testclient import TestClient


@pytest.mark.asyncio
async def test_processing_service_creates_db_record(monkeypatch):
    """Verify Processing Service creates and queues a database job."""

    fake_job = SimpleNamespace(
        id=201,
        name="Integration Test Job",
        job_type="report",
        priority="medium",
        status="QUEUED",
        idempotency_key="integration-test-201",
    )

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute.return_value = mock_result

    async def mock_refresh(job):
        job.id = 201

    mock_db.refresh.side_effect = mock_refresh

    # Capture the newly created Job object.
    def mock_add(job):
        fake_job.name = job.name
        fake_job.job_type = job.job_type
        fake_job.priority = job.priority
        fake_job.idempotency_key = job.idempotency_key
        job.id = 201

    mock_db.add = MagicMock(side_effect=mock_add)

    async def override_get_db():
        yield mock_db

    # Mock Redis queue.
    mock_redis = AsyncMock()
    mock_redis.enqueue_job.return_value = MagicMock()

    mock_create_pool = AsyncMock(return_value=mock_redis)

    monkeypatch.setattr("app.services.job_service.create_pool", mock_create_pool)

    app.dependency_overrides[verify_internal_service] = lambda: True
    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/internal/v1/jobs",
            json={
                "name": "Integration Test Job",
                "job_type": "report",
                "priority": "medium",
            },
            headers={
                "X-Internal-Secret": "test-secret",
                "Idempotency-Key": "integration-test-201",
                "X-Correlation-ID": "correlation-test-201",
                "X-Request-ID": "request-test-201",
            },
        )

        assert response.status_code == 201
        assert response.json()["id"] == 201
        assert response.json()["status"] == "QUEUED"

        mock_db.add.assert_called_once()
        assert mock_db.commit.await_count == 2

        mock_redis.enqueue_job.assert_awaited_once()

        mock_redis.aclose.assert_awaited_once()

    finally:
        app.dependency_overrides.clear()
