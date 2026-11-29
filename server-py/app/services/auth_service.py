from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.exceptions import BizException
from app.db.models import User
from app.schemas import AuthTokenResponse, LoginRequest, RegisterRequest
from app.security.jwt_service import (
    generate_access_token,
    generate_refresh_token,
    hash_password,
    parse_token,
    verify_password,
)


def register(db: Session, request: RegisterRequest) -> None:
    existing = db.scalar(select(User).where(User.username == request.username))
    if existing is not None:
        raise BizException("username already exists")
    now = datetime.now()
    user = User(
        username=request.username,
        password_hash=hash_password(request.password),
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    db.commit()


def login(db: Session, request: LoginRequest) -> AuthTokenResponse:
    user = db.scalar(select(User).where(User.username == request.username))
    if user is None or not verify_password(request.password, user.password_hash):
        raise BizException("username or password error")
    return AuthTokenResponse(
        accessToken=generate_access_token(user.id, user.username),
        refreshToken=generate_refresh_token(user.id, user.username),
    )


def refresh(refresh_token: str) -> AuthTokenResponse:
    try:
        claims = parse_token(refresh_token)
    except BizException:
        raise BizException("invalid refresh token") from None
    if claims.get("tokenType") != "refresh":
        raise BizException("invalid refresh token")
    user_id = int(claims["sub"])
    username = claims.get("username") or ""
    return AuthTokenResponse(
        accessToken=generate_access_token(user_id, username),
        refreshToken=generate_refresh_token(user_id, username),
    )
