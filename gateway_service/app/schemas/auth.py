from pydantic import BaseModel, Field


class UserRegisterRequest(BaseModel):
    """Validate new user registration data."""

    username: str = Field(
        min_length=3,
        max_length=50
    )

    password: str = Field(
        min_length=8,
        max_length=128
    )


class UserLoginRequest(BaseModel):
    """Validate user login credentials."""

    username: str
    password: str


class TokenResponse(BaseModel):
    """Define the JWT token response."""

    access_token: str
    token_type: str = "bearer"
    