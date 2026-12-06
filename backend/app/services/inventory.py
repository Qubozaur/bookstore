from collections.abc import Sequence

from redis import Redis
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cache import invalidate_catalog
from app.errors import NotFoundError, RuleViolationError
from app.models import Book, StockMovement, User
from app.schemas import StockMovementCreate
from app.services.books import get_book


def list_movements(db: Session, book_id: int, limit: int = 100) -> Sequence[StockMovement]:
    get_book(db, book_id)
    return db.scalars(
        select(StockMovement)
        .where(StockMovement.book_id == book_id)
        .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        .limit(limit)
    ).all()


def record_movement(
    db: Session, redis: Redis, book_id: int, data: StockMovementCreate, user: User
) -> StockMovement:
    """Apply a delivery or manual adjustment and log it in the stock history."""
    book = db.scalar(
        select(Book)
        .where(Book.id == book_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if book is None:
        raise NotFoundError(f"Book {book_id} not found")
    if book.stock_quantity + data.change < 0:
        db.rollback()
        raise RuleViolationError(
            f"Stock cannot go below zero (currently {book.stock_quantity} in stock)"
        )

    book.stock_quantity += data.change
    movement = StockMovement(
        book=book, change=data.change, reason=data.reason, note=data.note, user=user
    )
    db.add(movement)
    db.commit()

    invalidate_catalog(redis)
    return movement
