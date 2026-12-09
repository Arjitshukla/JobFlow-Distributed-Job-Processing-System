from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from app import main
from app.db.database import get_db
from app.dependencies.auth import verify_internal_service
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError


@pytest.mark.asyncio
async def test_duplicate_idempotency_key_returns_existing_job():
    """Verify duplicate idempotency key does not create another job."""
    existing_job = SimpleNamespace(
        id=101,
        name="Test Job",
        job_type="report",
        priority="medium",
        status="QUEUED",
        idempotency_key="duplicate-test-101",
    )

    # Mock database query result.
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = existing_job

    mock_db = AsyncMock()
    mock_db.execute.return_value = mock_result

    async def override_get_db():
        yield mock_db

    # Override authentication and database dependencies.
    app.dependency_overrides[verify_internal_service] = lambda: True
    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/internal/v1/jobs",
            json={"name": "Test Job", "job_type": "report", "priority": "medium"},
            headers={
                "X-Internal-Secret": "test-secret",
                "Idempotency-Key": "duplicate-test-101",
            },
        )

        assert response.status_code == 201
        assert response.json()["id"] == 101
        assert response.json()["status"] == "QUEUED"

        # Existing job should be returned without creating another.
        mock_db.add.assert_not_called()
        mock_db.commit.assert_not_awaited()

        # Only the idempotency lookup should execute.
        mock_db.execute.assert_awaited_once()

    finally:
        app.dependency_overrides.clear()


def test_health_endpoint():
    """Verify Processing Service health endpoint."""

    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_readiness_fails_when_database_unavailable(monkeypatch):
    """Verify readiness returns 503 when PostgreSQL is unavailable."""

    # Simulate a database connection failure.
    mock_connection = MagicMock()
    mock_connection.execute = AsyncMock(
        side_effect=SQLAlchemyError("Database unavailable")
    )

    # Mock async database connection context manager.
    mock_context = MagicMock()
    mock_context.__aenter__ = AsyncMock(return_value=mock_connection)
    mock_context.__aexit__ = AsyncMock(return_value=None)

    mock_engine = MagicMock()
    mock_engine.connect.return_value = mock_context

    monkeypatch.setattr(main, "engine", mock_engine)

    client = TestClient(main.app)

    response = client.get("/ready")

    assert response.status_code == 503

    assert response.json()["detail"] == ("Required dependencies are unavailable")

    # Redis should not be checked after database failure.
    mock_engine.connect.assert_called_once()


def test_job_not_found():
    """Verify Processing Service returns 404 for a missing job."""

    app.dependency_overrides[verify_internal_service] = lambda: True

    try:
        client = TestClient(app)

        response = client.get(
            "/internal/v1/jobs/999999", headers={"X-Internal-Secret": "test-secret"}
        )

        assert response.status_code == 404
        assert response.json()["detail"] == "Job not found"

    finally:
        app.dependency_overrides.clear()
