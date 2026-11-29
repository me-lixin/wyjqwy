from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.response import ApiResponse
from app.db.session import get_db
from app.schemas import TransactionUpsertRequest, VoiceTransactionRequest
from app.security.deps import get_current_user_id
from app.services import transaction_service
from app.util_json import dump_model

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


@router.get("")
def list_transactions(
    type: int | None = None,
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    result = transaction_service.list_transactions(db, user_id, from_, to, type, page, size)
    return ApiResponse.ok(dump_model(result))


@router.get("/{id}")
def detail(
    id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    return ApiResponse.ok(dump_model(transaction_service.detail(db, user_id, id)))


@router.post("")
def create(
    request: TransactionUpsertRequest,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    return ApiResponse.ok(transaction_service.create(db, user_id, request))


@router.post("/voice")
def create_by_voice(
    request: VoiceTransactionRequest,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    result = transaction_service.create_by_voice(db, user_id, request)
    return ApiResponse.ok(dump_model(result))


@router.put("/{id}")
def update(
    id: int,
    request: TransactionUpsertRequest,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    transaction_service.update(db, user_id, id, request)
    return ApiResponse.ok()


@router.delete("/{id}")
def delete(
    id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    transaction_service.delete(db, user_id, id)
    return ApiResponse.ok()
