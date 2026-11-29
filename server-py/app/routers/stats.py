from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.response import ApiResponse
from app.db.session import get_db
from app.security.deps import get_current_user_id
from app.services import stats_service
from app.util_json import dump_model

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/summary")
def summary(
    from_: datetime = Query(alias="from"),
    to: datetime = Query(),
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    return ApiResponse.ok(dump_model(stats_service.summary(db, user_id, from_, to)))


@router.get("/trend")
def trend(
    from_: datetime = Query(alias="from"),
    to: datetime = Query(),
    type: int | None = None,
    granularity: str = "day",
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    rows = stats_service.trend(db, user_id, from_, to, type, granularity)
    return ApiResponse.ok([dump_model(r) for r in rows])


@router.get("/by-category")
def by_category(
    from_: datetime = Query(alias="from"),
    to: datetime = Query(),
    type: int = Query(),
    limit: int | None = None,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    rows = stats_service.by_category(db, user_id, from_, to, type, 10 if limit is None else limit)
    return ApiResponse.ok([dump_model(r) for r in rows])
