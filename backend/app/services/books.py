from collections.abc import Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.errors import ConflictError, NotFoundError
from app.models import Author, Book, Category
from app.schemas import BookCreate, BookFilters, BookUpdate

_SORT_COLUMNS = {
    "title": Book.title.asc(),
    "-title": Book.title.desc(),
    "price": Book.price.asc(),
    "-price": Book.price.desc(),
    "stock": Book.stock_quantity.asc(),
    "-stock": Book.stock_quantity.desc(),
    "newest": Book.created_at.desc(),
}


LIKE_ESCAPE = "/"


def _like_pattern(text: str) -> str:
    escaped = text.replace("/", "//").replace("%", "/%").replace("_", "/_")
    return f"%{escaped}%"


def list_books(db: Session, filters: BookFilters) -> tuple[Sequence[Book], int]:
    query = select(Book)
    if not filters.include_inactive:
        query = query.where(Book.is_active.is_(True))
    if filters.category_id is not None:
        query = query.where(Book.category_id == filters.category_id)
    if search := filters.q.strip():
        pattern = _like_pattern(search)
        query = query.where(
            or_(
                Book.title.ilike(pattern, escape=LIKE_ESCAPE),
                Book.isbn.ilike(pattern.replace("-", ""), escape=LIKE_ESCAPE),
                Book.authors.any(Author.name.ilike(pattern, escape=LIKE_ESCAPE)),
            )
        )

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(
        query.order_by(_SORT_COLUMNS[filters.sort], Book.id)
        .offset((filters.page - 1) * filters.page_size)
        .limit(filters.page_size)
    ).all()
    return items, total


def get_book(db: Session, book_id: int) -> Book:
    book = db.get(Book, book_id)
    if book is None:
        raise NotFoundError(f"Book {book_id} not found")
    return book


def _ensure_isbn_free(db: Session, isbn: str, exclude_id: int | None = None) -> None:
    query = select(Book.id).where(Book.isbn == isbn)
    if exclude_id is not None:
        query = query.where(Book.id != exclude_id)
    if db.scalar(query) is not None:
        raise ConflictError(f"A book with ISBN {isbn} already exists")


def _load_category(db: Session, category_id: int | None) -> Category | None:
    if category_id is None:
        return None
    category = db.get(Category, category_id)
    if category is None:
        raise NotFoundError(f"Category {category_id} not found")
    return category


def _load_authors(db: Session, author_ids: list[int]) -> list[Author]:
    unique_ids = set(author_ids)
    authors = db.scalars(select(Author).where(Author.id.in_(unique_ids))).all()
    missing = unique_ids - {author.id for author in authors}
    if missing:
        raise NotFoundError(f"Authors not found: {sorted(missing)}")
    return list(authors)


def create_book(db: Session, data: BookCreate) -> Book:
    _ensure_isbn_free(db, data.isbn)
    book = Book(
        isbn=data.isbn,
        title=data.title,
        description=data.description,
        price=data.price,
        publication_year=data.publication_year,
        category=_load_category(db, data.category_id),
        authors=_load_authors(db, data.author_ids),
    )
    db.add(book)
    db.commit()
    return book


def update_book(db: Session, book_id: int, data: BookUpdate) -> Book:
    book = get_book(db, book_id)
    changes = data.model_dump(exclude_unset=True)

    if "isbn" in changes:
        _ensure_isbn_free(db, changes["isbn"], exclude_id=book.id)
    if "category_id" in changes:
        book.category = _load_category(db, changes.pop("category_id"))
    if "author_ids" in changes:
        book.authors = _load_authors(db, changes.pop("author_ids"))
    for field, value in changes.items():
        setattr(book, field, value)

    db.commit()
    return book
