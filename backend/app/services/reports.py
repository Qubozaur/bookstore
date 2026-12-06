import logging
from collections.abc import Mapping
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from redis import Redis, RedisError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Book, Sale, SaleItem
from app.schemas import BestsellerOut, SaleBook, SalesSummary

logger = logging.getLogger(__name__)

BESTSELLERS_KEY = "bestsellers"


def day_range(date_from: date, date_to: date) -> tuple[datetime, datetime]:
    """Inclusive calendar days -> half-open UTC datetime range [start, end)."""
    start = datetime.combine(date_from, time.min, tzinfo=UTC)
    end = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=UTC)
    return start, end


def sales_summary(db: Session, date_from: date, date_to: date) -> SalesSummary:
    start, end = day_range(date_from, date_to)
    in_range = (Sale.created_at >= start, Sale.created_at < end)

    sales_count, revenue = db.execute(
        select(func.count(Sale.id), func.coalesce(func.sum(Sale.total), 0)).where(*in_range)
    ).one()
    items_sold = db.scalar(
        select(func.coalesce(func.sum(SaleItem.quantity), 0)).join(Sale).where(*in_range)
    )
    return SalesSummary(
        date_from=date_from,
        date_to=date_to,
        sales_count=sales_count,
        items_sold=int(items_sold or 0),
        revenue=Decimal(revenue).quantize(Decimal("0.01")),
    )


def low_stock(db: Session, threshold: int) -> list[Book]:
    return list(
        db.scalars(
            select(Book)
            .where(Book.is_active.is_(True), Book.stock_quantity <= threshold)
            .order_by(Book.stock_quantity, Book.title)
        ).all()
    )


def record_bestsellers(redis: Redis, quantities: Mapping[int, int]) -> None:
    try:
        if not redis.exists(BESTSELLERS_KEY):
            return
        pipe = redis.pipeline()
        for book_id, quantity in quantities.items():
            pipe.zincrby(BESTSELLERS_KEY, quantity, str(book_id))
        pipe.execute()
    except RedisError:
        logger.warning("Could not update bestseller ranking", exc_info=True)


def rebuild_bestsellers(db: Session, redis: Redis) -> dict[int, int]:
    totals = {
        book_id: int(quantity)
        for book_id, quantity in db.execute(
            select(SaleItem.book_id, func.sum(SaleItem.quantity)).group_by(SaleItem.book_id)
        ).all()
    }
    try:
        pipe = redis.pipeline()
        pipe.delete(BESTSELLERS_KEY)
        if totals:
            pipe.zadd(BESTSELLERS_KEY, {str(book_id): qty for book_id, qty in totals.items()})
        pipe.execute()
    except RedisError:
        logger.warning("Could not store bestseller ranking", exc_info=True)
    return totals


def bestsellers(db: Session, redis: Redis, limit: int) -> list[BestsellerOut]:
    ranking: list[tuple[int, int]]
    try:
        if not redis.exists(BESTSELLERS_KEY):
            rebuild_bestsellers(db, redis)
        ranking = [
            (int(member), int(score))
            for member, score in redis.zrevrange(BESTSELLERS_KEY, 0, limit - 1, withscores=True)
        ]
    except RedisError:
        logger.warning("Bestseller ranking unavailable, computing from database", exc_info=True)
        totals = rebuild_bestsellers(db, redis)
        ranking = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)[:limit]

    books = {book.id: book for book in db.scalars(select(Book).where(Book.id.in_(dict(ranking))))}
    return [
        BestsellerOut(book=SaleBook.model_validate(books[book_id]), quantity_sold=quantity)
        for book_id, quantity in ranking
        if book_id in books
    ]
