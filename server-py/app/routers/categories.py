from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import ApiResponse
from app.db.session import get_db
from app.schemas import CategoryMigrateRequest, CategoryUpsertRequest
from app.security.deps import get_current_user_id
from app.services import category_service
from app.util_json import dump_model

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("")
def list_categories(
    type: int | None = None,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    rows = category_service.list_categories(db, user_id, type)
    return ApiResponse.ok([dump_model(r) for r in rows])


@router.post("")
def create(
    request: CategoryUpsertRequest,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    category_service.create_category(db, user_id, request)
    return ApiResponse.ok()


@router.put("/{id}")
def update(
    id: int,
    request: CategoryUpsertRequest,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    category_service.update_category(db, user_id, id, request)
    return ApiResponse.ok()


@router.delete("/{id}")
def delete(
    id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    result = category_service.try_delete(db, user_id, id)
    return ApiResponse.ok(dump_model(result))


@router.post("/{id}/migrate-and-delete")
def migrate_and_delete(
    id: int,
    request: CategoryMigrateRequest,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    category_service.migrate_and_delete(db, user_id, id, request.targetCategoryId)
    return ApiResponse.ok()
