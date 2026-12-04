from fastapi import HTTPException, status

from app.data.store import users
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)


def register_user(username: str, password: str) -> dict:
    """Register a new user with a securely hashed password."""

    # Prevent duplicate username registration.
    if username in users:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists"
        )

    # Store only the hashed password, never the plain-text password.
    users[username] = {
        "username": username,
        "hashed_password": hash_password(password),
        "role": "user"
    }

    return {
        "username": username,
        "role": "user"
    }


def login_user(username: str, password: str) -> dict:
    """Authenticate user and generate an access token."""

    user = users.get(username)

    # Verify username and password.
    if user is None or not verify_password(
        password,
        user["hashed_password"]
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    # Generate JWT after successful authentication.
    access_token = create_access_token(
        username=user["username"],
        role=user["role"]
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }