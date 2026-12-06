from collections import Counter
from collections.abc import Sequence
from decimal import Decimal

from redis import Redis
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cache import invalidate_catalog
from app.errors import ConflictError, NotFoundError
from app.models import Book, MovementReason, Sale, SaleItem, StockMovement, User
from app.schemas import SaleCreate, SaleFilters
from app.services.reports import day_range, record_bestsellers


def create_sale(db: Session, redis: Redis, data: SaleCreate, seller: User) -> Sale:
    """Sell books in one transaction: all items succeed or nothing changes."""
    quantities = Counter[int]()
    for item in data.items:
        quantities[item.book_id] += item.quantity

    try:
        books = {
            book.id: book
            for book in db.scalars(
                select(Book)
                .where(Book.id.in_(quantities))
                .order_by(Book.id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        }

        sale = Sale(seller=seller, total=Decimal("0.00"))
        db.add(sale)
        for book_id in sorted(quantities):
            quantity = quantities[book_id]
            book = books.get(book_id)
            if book is None or not book.is_active:
                raise NotFoundError(f"Book {book_id} not found")
            if book.stock_quantity < quantity:
                raise ConflictError(
                    f"Not enough stock for '{book.title}': requested {quantity}, "
                    f"available {book.stock_quantity}"
                )

            book.stock_quantity -= quantity
            sale.items.append(SaleItem(book=book, quantity=quantity, unit_price=book.price))
            sale.total += book.price * quantity
            db.add(
                StockMovement(
                    book=book,
                    change=-quantity,
                    reason=MovementReason.SALE,
                    user=seller,
                    sale=sale,
                )
            )
        db.commit()
    except Exception:
        db.rollback()
        raise

    record_bestsellers(redis, quantities)
    invalidate_catalog(redis)
    return sale


def get_sale(db: Session, sale_id: int) -> Sale:
    sale = db.get(Sale, sale_id)
    if sale is None:
        raise NotFoundError(f"Sale {sale_id} not found")
    return sale


def list_sales(db: Session, filters: SaleFilters) -> tuple[Sequence[Sale], int]:
    query = select(Sale)
    if filters.date_from is not None:
        query = query.where(Sale.created_at >= day_range(filters.date_from, filters.date_from)[0])
    if filters.date_to is not None:
        query = query.where(Sale.created_at < day_range(filters.date_to, filters.date_to)[1])

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(
        query.order_by(Sale.created_at.desc(), Sale.id.desc())
        .offset((filters.page - 1) * filters.page_size)
        .limit(filters.page_size)
    ).all()
    return items, total
