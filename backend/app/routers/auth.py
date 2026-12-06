from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from app.deps import CurrentUser, DbSession, RedisClient
from app.models import User
from app.rate_limit import check_login_attempt, reset_login_attempts
from app.schemas import Token, UserOut
from app.security import DUMMY_PASSWORD_HASH, create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login(
    request: Request,
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
    redis: RedisClient,
) -> Token:
    """Exchange e-mail (sent as `username`) and password for a bearer token."""
    client_ip = request.client.host if request.client else "unknown"
    check_login_attempt(redis, client_ip, form.username)

    user = db.scalar(select(User).where(User.email == form.username.strip().lower()))
    password_ok = verify_password(
        form.password, user.password_hash if user else DUMMY_PASSWORD_HASH
    )
    if user is None or not password_ok or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect e-mail or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    reset_login_attempts(redis, client_ip, form.username)
    return Token(access_token=create_access_token(str(user.id)))


@router.get("/me")
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
