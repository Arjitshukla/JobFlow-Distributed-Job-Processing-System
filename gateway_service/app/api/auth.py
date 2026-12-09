from fastapi import APIRouter, status

from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
)
from app.services.auth_service import (
    login_user,
    register_user,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegisterRequest):
    """Register a new user."""

    return register_user(username=payload.username, password=payload.password)


@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLoginRequest):
    """Authenticate user and return JWT access token."""

    return login_user(username=payload.username, password=payload.password)
