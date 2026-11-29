from datetime import datetime
from decimal import Decimal

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.ai.voice_accounting import ParsedVoiceTransaction, parse_voice_text
from app.common.exceptions import BizException
from app.common.response import PageResponse
from app.db.models import Category, Transaction
from app.schemas import (
    TransactionOut,
    TransactionUpsertRequest,
    VoiceTransactionRequest,
    VoiceTransactionResult,
)


def list_transactions(
    db: Session,
    user_id: int,
    from_: datetime | None,
    to: datetime | None,
    type_: int | None,
    page: int,
    size: int,
) -> PageResponse:
    filters = [Transaction.user_id == user_id]
    if type_ is not None:
        filters.append(Transaction.type == type_)
    if from_ is not None:
        filters.append(Transaction.occurred_at >= from_)
    if to is not None:
        filters.append(Transaction.occurred_at < to)

    total = db.scalar(select(func.count()).select_from(Transaction).where(and_(*filters))) or 0
    offset = max(page - 1, 0) * size
    rows = db.scalars(
        select(Transaction)
        .where(and_(*filters))
        .order_by(Transaction.occurred_at.desc(), Transaction.id.desc())
        .offset(offset)
        .limit(size)
    ).all()
    records = [_to_response(db, t) for t in rows]
    return PageResponse(page=page, size=size, total=int(total), records=records)


def detail(db: Session, user_id: int, tx_id: int) -> TransactionOut:
    return _to_response(db, _must_get_owned(db, user_id, tx_id))


def create(db: Session, user_id: int, request: TransactionUpsertRequest) -> int:
    now = datetime.now()
    entity = Transaction(
        user_id=user_id,
        type=request.type,
        amount=request.amount,
        category_id=request.categoryId,
        note=request.note,
        occurred_at=request.occurredAt,
        created_at=now,
        updated_at=now,
    )
    db.add(entity)
    db.commit()
    db.refresh(entity)
    return entity.id


def create_by_voice(db: Session, user_id: int, request: VoiceTransactionRequest) -> VoiceTransactionResult:
    if request is None:
        raise BizException("request is required")
    voice_text = (request.voiceText or "").strip()
    if not voice_text:
        raise BizException("voiceText or audioBase64 is required")
    fallback = request.occurredAt or datetime.now()
    categories = db.scalars(
        select(Category)
        .where(or_(Category.user_id == 0, Category.user_id == user_id))
        .order_by(Category.user_id.desc(), Category.sort.desc(), Category.id.asc())
    ).all()
    if not categories:
        raise BizException("no categories available")
    parsed_list = parse_voice_text(voice_text, categories, fallback)
    if not parsed_list:
        raise BizException("AI 未解析出任何记账项")
    ids: list[int] = []
    for parsed in parsed_list:
        matched = next((c for c in categories if c.id == parsed.category_id), None)
        if matched is None:
            raise BizException("AI 分类不在可用范围内")
        if matched.type != parsed.type:
            raise BizException("AI 分类与收支类型不匹配")
        now = datetime.now()
        entity = Transaction(
            user_id=user_id,
            type=parsed.type,
            amount=parsed.amount,
            category_id=parsed.category_id,
            note=parsed.note,
            occurred_at=parsed.occurred_at,
            created_at=now,
            updated_at=now,
        )
        db.add(entity)
        db.flush()
        ids.append(entity.id)
    db.commit()
    return VoiceTransactionResult(saved=True, transactionIds=ids)


def update(db: Session, user_id: int, tx_id: int, request: TransactionUpsertRequest) -> None:
    entity = _must_get_owned(db, user_id, tx_id)
    entity.type = request.type
    entity.amount = request.amount
    entity.category_id = request.categoryId
    entity.note = request.note
    entity.occurred_at = request.occurredAt
    entity.updated_at = datetime.now()
    db.commit()


def delete(db: Session, user_id: int, tx_id: int) -> None:
    entity = _must_get_owned(db, user_id, tx_id)
    db.delete(entity)
    db.commit()


def _must_get_owned(db: Session, user_id: int, tx_id: int) -> Transaction:
    entity = db.get(Transaction, tx_id)
    if entity is None or entity.user_id != user_id:
        raise BizException("transaction not found")
    return entity


def _to_response(db: Session, entity: Transaction) -> TransactionOut:
    category = db.get(Category, entity.category_id)
    return TransactionOut(
        id=entity.id,
        type=entity.type,
        amount=entity.amount if isinstance(entity.amount, Decimal) else Decimal(str(entity.amount)),
        categoryId=entity.category_id,
        categoryName="已删除分类" if category is None else category.name,
        categoryIcon=None if category is None else category.icon,
        note=entity.note,
        occurredAt=entity.occurred_at,
    )
