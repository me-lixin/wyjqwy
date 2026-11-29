from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import ApiResponse
from app.db.session import get_db
from app.schemas import AuthTokenResponse, LoginRequest, RegisterRequest, TokenRefreshRequest
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register")
def register(request: RegisterRequest, db: Session = Depends(get_db)):
    auth_service.register(db, request)
    return ApiResponse.ok()


@router.post("/login")
def login(request: LoginRequest, db: Session = Depends(get_db)):
    data: AuthTokenResponse = auth_service.login(db, request)
    return ApiResponse.ok(data.model_dump())


@router.post("/refresh")
def refresh(request: TokenRefreshRequest):
    data = auth_service.refresh(request.refreshToken)
    return ApiResponse.ok(data.model_dump())
