
from fastapi import HTTPException


def create_error_response(
    code: str,
    message: str,
    request_id: str | None = None
) -> dict:
    """Create a consistent public API error response."""

    return {
        "error": {
            "code": code,
            "message": message,
            "request_id": request_id
        }
    }


class GatewayException(HTTPException):
    """Custom exception for Gateway API errors."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str
    ):
        self.error_code = code
        self.error_message = message

        super().__init__(
            status_code=status_code,
            detail=message
        )
