from datetime import datetime
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas import CategoryStat, StatsSummary, TrendPoint


def summary(db: Session, user_id: int, from_: datetime, to: datetime) -> StatsSummary:
    row = db.execute(
        text(
            """
            SELECT
                COALESCE(SUM(CASE WHEN type = 2 THEN amount END), 0) AS totalIncome,
                COALESCE(SUM(CASE WHEN type = 1 THEN amount END), 0) AS totalExpense,
                COALESCE(SUM(CASE WHEN type = 2 THEN amount END), 0)
                  - COALESCE(SUM(CASE WHEN type = 1 THEN amount END), 0) AS balance
            FROM book_transaction
            WHERE user_id = :user_id AND occurred_at >= :from_at AND occurred_at < :to_at
            """
        ),
        {"user_id": user_id, "from_at": from_, "to_at": to},
    ).mappings().one()
    return StatsSummary(
        totalIncome=Decimal(str(row["totalIncome"])),
        totalExpense=Decimal(str(row["totalExpense"])),
        balance=Decimal(str(row["balance"])),
    )


def trend(
    db: Session,
    user_id: int,
    from_: datetime,
    to: datetime,
    type_: int | None,
    granularity: str,
) -> list[TrendPoint]:
    fmt = "%Y-%m" if granularity == "month" else "%Y-%m-%d"
    sql = f"""
        SELECT DATE_FORMAT(occurred_at, :fmt) AS period,
               COALESCE(SUM(amount), 0) AS amount
        FROM book_transaction
        WHERE user_id = :user_id
          AND occurred_at >= :from_at
          AND occurred_at < :to_at
          {"AND type = :type" if type_ is not None else ""}
        GROUP BY period
        ORDER BY period
    """
    params: dict = {"fmt": fmt, "user_id": user_id, "from_at": from_, "to_at": to}
    if type_ is not None:
        params["type"] = type_
    rows = db.execute(text(sql), params).mappings().all()
    return [TrendPoint(period=r["period"], amount=Decimal(str(r["amount"]))) for r in rows]


def by_category(
    db: Session,
    user_id: int,
    from_: datetime,
    to: datetime,
    type_: int,
    limit: int,
) -> list[CategoryStat]:
    rows = db.execute(
        text(
            """
            SELECT
                t.category_id AS categoryId,
                COALESCE(c.name, '已删除分类') AS categoryName,
                COALESCE(SUM(t.amount), 0) AS amount
            FROM book_transaction t
            LEFT JOIN category c ON c.id = t.category_id
            WHERE t.user_id = :user_id
              AND t.occurred_at >= :from_at
              AND t.occurred_at < :to_at
              AND t.type = :type
            GROUP BY t.category_id, c.name
            ORDER BY amount DESC
            LIMIT :limit
            """
        ),
        {"user_id": user_id, "from_at": from_, "to_at": to, "type": type_, "limit": limit},
    ).mappings().all()
    return [
        CategoryStat(
            categoryId=int(r["categoryId"]),
            categoryName=r["categoryName"],
            amount=Decimal(str(r["amount"])),
        )
        for r in rows
    ]
