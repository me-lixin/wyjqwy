from datetime import datetime
from decimal import Decimal

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.common.exceptions import BizException
from app.common.response import PageResponse
from app.db.models import Category, Template, Transaction
from app.schemas import TemplateOut, TemplateUpsertRequest


def list_templates(db: Session, user_id: int, type_: int | None, page: int, size: int) -> PageResponse:
    filters = [Template.user_id == user_id]
    if type_ is not None:
        filters.append(Template.type == type_)
    total = db.scalar(select(func.count()).select_from(Template).where(and_(*filters))) or 0
    offset = max(page - 1, 0) * size
    rows = db.scalars(
        select(Template)
        .where(and_(*filters))
        .order_by(Template.sort.desc(), Template.id.asc())
        .offset(offset)
        .limit(size)
    ).all()
    return PageResponse(
        page=page,
        size=size,
        total=int(total),
        records=[_to_response(db, t) for t in rows],
    )


def detail(db: Session, user_id: int, template_id: int) -> TemplateOut:
    return _to_response(db, _must_get_owned(db, user_id, template_id))


def create(db: Session, user_id: int, request: TemplateUpsertRequest) -> None:
    now = datetime.now()
    entity = Template(
        user_id=user_id,
        type=request.type,
        amount=request.amount,
        category_id=request.categoryId,
        note=request.note,
        sort=0 if request.sort is None else request.sort,
        created_at=now,
        updated_at=now,
    )
    db.add(entity)
    db.commit()


def update(db: Session, user_id: int, template_id: int, request: TemplateUpsertRequest) -> None:
    entity = _must_get_owned(db, user_id, template_id)
    entity.type = request.type
    entity.amount = request.amount
    entity.category_id = request.categoryId
    entity.note = request.note
    entity.sort = 0 if request.sort is None else request.sort
    entity.updated_at = datetime.now()
    db.commit()


def delete(db: Session, user_id: int, template_id: int) -> None:
    entity = _must_get_owned(db, user_id, template_id)
    db.delete(entity)
    db.commit()


def apply(db: Session, user_id: int, template_id: int) -> None:
    template = _must_get_owned(db, user_id, template_id)
    now = datetime.now()
    entity = Transaction(
        user_id=user_id,
        type=template.type,
        amount=template.amount if template.amount is not None else Decimal("0"),
        category_id=template.category_id,
        note=template.note,
        occurred_at=now,
        created_at=now,
        updated_at=now,
    )
    db.add(entity)
    db.commit()


def _must_get_owned(db: Session, user_id: int, template_id: int) -> Template:
    entity = db.get(Template, template_id)
    if entity is None or entity.user_id != user_id:
        raise BizException("template not found")
    return entity


def _to_response(db: Session, entity: Template) -> TemplateOut:
    category = db.get(Category, entity.category_id)
    return TemplateOut(
        id=entity.id,
        type=entity.type,
        amount=entity.amount,
        categoryId=entity.category_id,
        categoryName="已删除分类" if category is None else category.name,
        categoryIcon=None if category is None else category.icon,
        note=entity.note,
        sort=entity.sort,
    )
