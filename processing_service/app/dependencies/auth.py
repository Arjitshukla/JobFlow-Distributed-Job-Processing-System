import secrets
from fastapi import Header, HTTPException, status
from app.core.config import settings


async def verify_internal_service(
    internal_secret: str | None = Header(
        default=None,
        alias="X-Internal-Secret"
    )
):
    """Verify that the request comes from an authorized internal service."""

    # Reject requests when the internal authentication header is missing.
    if not internal_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing internal authentication header"
        )

    # Compare secrets safely to avoid ordinary string comparison timing leaks.
    if not secrets.compare_digest(
        internal_secret,
        settings.internal_service_secret
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid internal service credentials"
        )

    return True
