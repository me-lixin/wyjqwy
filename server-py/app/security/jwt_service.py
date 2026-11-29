from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app.common.exceptions import BizException
from app.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _secret() -> str:
    return get_settings().jwt_secret


def generate_access_token(user_id: int, username: str) -> str:
    settings = get_settings()
    return _build_token(user_id, username, "access", settings.jwt_access_expire_seconds)


def generate_refresh_token(user_id: int, username: str) -> str:
    settings = get_settings()
    return _build_token(user_id, username, "refresh", settings.jwt_refresh_expire_seconds)


def _build_token(user_id: int, username: str, token_type: str, expires_in: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "username": username,
        "tokenType": token_type,
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
    }
    return jwt.encode(payload, _secret(), algorithm="HS256")


def parse_token(token: str) -> dict:
    try:
        return jwt.decode(token, _secret(), algorithms=["HS256"])
    except jwt.PyJWTError as e:
        raise BizException("invalid token") from e
