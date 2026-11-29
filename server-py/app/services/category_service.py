from datetime import datetime

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session

from app.common.exceptions import BizException
from app.db.models import Category, Transaction
from app.schemas import CategoryDeleteResult, CategoryOut, CategoryUpsertRequest


def list_categories(db: Session, user_id: int, type_: int | None) -> list[CategoryOut]:
    q = select(Category).where(or_(Category.user_id == 0, Category.user_id == user_id))
    if type_ is not None:
        q = q.where(Category.type == type_)
    q = q.order_by(Category.user_id.desc(), Category.sort.desc(), Category.id.asc())
    rows = db.scalars(q).all()
    return [
        CategoryOut(
            id=c.id,
            userId=c.user_id,
            type=c.type,
            name=c.name,
            icon=c.icon,
            sort=c.sort,
            createdAt=c.created_at,
            updatedAt=c.updated_at,
        )
        for c in rows
    ]


def create_category(db: Session, user_id: int, request: CategoryUpsertRequest) -> None:
    now = datetime.now()
    entity = Category(
        user_id=user_id,
        type=request.type,
        name=request.name,
        icon=request.icon,
        sort=0 if request.sort is None else request.sort,
        created_at=now,
        updated_at=now,
    )
    db.add(entity)
    db.commit()


def update_category(db: Session, user_id: int, category_id: int, request: CategoryUpsertRequest) -> None:
    entity = _must_get_owned(db, user_id, category_id)
    entity.type = request.type
    entity.name = request.name
    entity.icon = request.icon
    entity.sort = 0 if request.sort is None else request.sort
    entity.updated_at = datetime.now()
    db.commit()


def try_delete(db: Session, user_id: int, category_id: int) -> CategoryDeleteResult:
    _must_get_owned(db, user_id, category_id)
    pending = db.scalar(
        select(func.count())
        .select_from(Transaction)
        .where(and_(Transaction.user_id == user_id, Transaction.category_id == category_id))
    ) or 0
    if pending > 0:
        return CategoryDeleteResult(deleted=False, pendingTransactionCount=int(pending))
    entity = db.get(Category, category_id)
    db.delete(entity)
    db.commit()
    return CategoryDeleteResult(deleted=True, pendingTransactionCount=0)


def migrate_and_delete(db: Session, user_id: int, source_id: int, target_id: int) -> None:
    if source_id == target_id:
        raise BizException("target must differ from source")
    source = _must_get_owned(db, user_id, source_id)
    target = _must_get_visible(db, user_id, target_id)
    if source.type != target.type:
        raise BizException("category type mismatch")
    db.execute(
        update(Transaction)
        .where(and_(Transaction.user_id == user_id, Transaction.category_id == source_id))
        .values(category_id=target_id, updated_at=datetime.now())
    )
    db.delete(source)
    db.commit()


def _must_get_owned(db: Session, user_id: int, category_id: int) -> Category:
    entity = db.get(Category, category_id)
    if entity is None or entity.user_id != user_id:
        raise BizException("category not found")
    return entity


def _must_get_visible(db: Session, user_id: int, category_id: int) -> Category:
    entity = db.get(Category, category_id)
    if entity is None:
        raise BizException("category not found")
    owner = 0 if entity.user_id is None else entity.user_id
    if owner != 0 and entity.user_id != user_id:
        raise BizException("category not found")
    return entity
