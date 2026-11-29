from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.security.jwt_service import parse_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> int:
    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=401, detail="unauthorized")
    try:
        claims = parse_token(credentials.credentials)
    except Exception:
        raise HTTPException(status_code=401, detail="unauthorized") from None
    if claims.get("tokenType") != "access":
        raise HTTPException(status_code=401, detail="unauthorized")
    try:
        return int(claims["sub"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="unauthorized") from None


DbDep = Depends(get_db)
UserDep = Depends(get_current_user_id)
