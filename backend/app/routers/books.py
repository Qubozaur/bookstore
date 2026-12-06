from typing import Annotated, Any

from fastapi import APIRouter, Query, Response, status

from app import cache
from app.deps import AdminUser, CurrentUser, DbSession, RedisClient
from app.schemas import BookCreate, BookFilters, BookOut, BookUpdate, Page
from app.services import books as service

router = APIRouter(prefix="/books", tags=["books"])


@router.get("", response_model=Page[BookOut])
def list_books(
    filters: Annotated[BookFilters, Query()], db: DbSession, redis: RedisClient, _user: CurrentUser
) -> Any:
    def load() -> dict[str, Any]:
        items, total = service.list_books(db, filters)
        page = Page[BookOut](
            items=[BookOut.model_validate(book) for book in items],
            total=total,
            page=filters.page,
            page_size=filters.page_size,
        )
        return page.model_dump(mode="json")

    return cache.get_or_load(redis, "books", filters.model_dump(mode="json"), load)


@router.get("/{book_id}", response_model=BookOut)
def get_book(book_id: int, db: DbSession, redis: RedisClient, _user: CurrentUser) -> Any:
    def load() -> dict[str, Any]:
        return BookOut.model_validate(service.get_book(db, book_id)).model_dump(mode="json")

    return cache.get_or_load(redis, "book", {"id": book_id}, load)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_book(data: BookCreate, db: DbSession, redis: RedisClient, _admin: AdminUser) -> BookOut:
    book = service.create_book(db, data)
    cache.invalidate_catalog(redis)
    return BookOut.model_validate(book)


@router.patch("/{book_id}")
def update_book(
    book_id: int, data: BookUpdate, db: DbSession, redis: RedisClient, _admin: AdminUser
) -> BookOut:
    book = service.update_book(db, book_id, data)
    cache.invalidate_catalog(redis)
    return BookOut.model_validate(book)


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_book(book_id: int, db: DbSession, redis: RedisClient, _admin: AdminUser) -> Response:
    """Soft delete: the book disappears from the catalog but stays in sales history."""
    service.update_book(db, book_id, BookUpdate(is_active=False))
    cache.invalidate_catalog(redis)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
