from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import ApiResponse
from app.db.session import get_db
from app.schemas import TemplateUpsertRequest
from app.security.deps import get_current_user_id
from app.services import template_service
from app.util_json import dump_model

router = APIRouter(prefix="/api/templates", tags=["templates"])


@router.get("")
def list_templates(
    type: int | None = None,
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    result = template_service.list_templates(db, user_id, type, page, size)
    return ApiResponse.ok(dump_model(result))


@router.get("/{id}")
def detail(
    id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    return ApiResponse.ok(dump_model(template_service.detail(db, user_id, id)))


@router.post("")
def create(
    request: TemplateUpsertRequest,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    template_service.create(db, user_id, request)
    return ApiResponse.ok()


@router.put("/{id}")
def update(
    id: int,
    request: TemplateUpsertRequest,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    template_service.update(db, user_id, id, request)
    return ApiResponse.ok()


@router.delete("/{id}")
def delete(
    id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    template_service.delete(db, user_id, id)
    return ApiResponse.ok()


@router.post("/{id}/apply")
def apply(
    id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    template_service.apply(db, user_id, id)
    return ApiResponse.ok()
