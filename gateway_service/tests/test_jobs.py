from unittest.mock import AsyncMock

import pytest
from app.api import routes
from app.dependencies.auth import get_current_user
from app.main import app
from app.schemas.job import JobResponse
from fastapi.testclient import TestClient


# Testing Docker bind mount
@pytest.fixture
def client():
    """Create a test client with mocked authentication."""

    app.dependency_overrides[get_current_user] = lambda: {
        "user_id": "1",
        "role": "user",
    }

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_create_job_success(client, monkeypatch):
    """Verify Gateway successfully creates a job."""

    mock_job = JobResponse(
        id=101, name="Test Job", job_type="report", priority="medium", status="QUEUED"
    )

    mock_create = AsyncMock(return_value=mock_job)

    monkeypatch.setattr(routes, "create_processing_job", mock_create)

    response = client.post(
        "/api/v1/jobs",
        json={"name": "Test Job", "job_type": "report", "priority": "medium"},
        headers={
            "Idempotency-Key": "test-key-101",
            "X-Correlation-ID": "test-correlation-101",
            "X-Request-ID": "test-request-101",
        },
    )

    assert response.status_code == 201
    assert response.json()["id"] == 101
    assert response.json()["status"] == "QUEUED"

    # Verify that Gateway forwards tracking headers.
    forwarded_headers = mock_create.await_args.kwargs["headers"]

    assert forwarded_headers["X-Correlation-ID"] == "test-correlation-101"
    assert forwarded_headers["X-Request-ID"] == "test-request-101"
    assert forwarded_headers["Idempotency-Key"] == "test-key-101"


def test_create_job_invalid_name(client):
    """Verify Gateway rejects job names shorter than 3 characters."""

    response = client.post(
        "/api/v1/jobs",
        json={"name": "AB", "job_type": "report", "priority": "medium"},
        headers={"Idempotency-Key": "test-invalid-101"},
    )

    assert response.status_code == 422


def test_create_job_without_token():
    """Verify job creation requires authentication."""

    response = TestClient(app).post(
        "/api/v1/jobs",
        json={"name": "Test Job", "job_type": "report", "priority": "medium"},
        headers={"Idempotency-Key": "test-auth-101"},
    )

    assert response.status_code == 401


def test_processing_service_timeout(client, monkeypatch):
    """Verify Gateway handles Processing Service timeout."""

    async def mock_timeout(*args, **kwargs):
        from app.core.errors import GatewayException

        raise GatewayException(
            status_code=504,
            code="PROCESSING_SERVICE_TIMEOUT",
            message="Processing Service timed out",
        )

    monkeypatch.setattr(routes, "create_processing_job", mock_timeout)

    response = client.post(
        "/api/v1/jobs",
        json={"name": "Timeout Job", "job_type": "report", "priority": "medium"},
        headers={"Idempotency-Key": "test-timeout-101"},
    )

    assert response.status_code == 504
    assert response.json()["error"]["code"] == "PROCESSING_SERVICE_TIMEOUT"


def test_processing_service_error(client, monkeypatch):
    """Verify Gateway handles Processing Service server errors."""

    async def mock_processing_error(*args, **kwargs):
        from app.core.errors import GatewayException

        raise GatewayException(
            status_code=502,
            code="PROCESSING_SERVICE_UNAVAILABLE",
            message="Processing Service is unavailable",
        )

    monkeypatch.setattr(routes, "create_processing_job", mock_processing_error)

    response = client.post(
        "/api/v1/jobs",
        json={"name": "Error Test Job", "job_type": "report", "priority": "medium"},
        headers={"Idempotency-Key": "test-error-101"},
    )

    assert response.status_code == 502
    assert response.json()["error"]["code"] == "PROCESSING_SERVICE_UNAVAILABLE"


def test_job_not_found(client, monkeypatch):
    """Verify Gateway returns 404 when a job does not exist."""

    async def mock_get_job(*args, **kwargs):
        from app.core.errors import GatewayException

        raise GatewayException(
            status_code=404, code="JOB_NOT_FOUND", message="Job not found"
        )

    monkeypatch.setattr(routes, "get_processing_job", mock_get_job)

    response = client.get("/api/v1/jobs/999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "JOB_NOT_FOUND"
