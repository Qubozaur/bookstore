from fastapi import APIRouter, Response, status
from sqlalchemy import exists, select

from app.cache import invalidate_catalog
from app.deps import AdminUser, CurrentUser, DbSession, RedisClient
from app.errors import ConflictError, NotFoundError
from app.models import Author, book_authors
from app.schemas import AuthorIn, AuthorOut

router = APIRouter(prefix="/authors", tags=["catalog"])


def _get_author(db: DbSession, author_id: int) -> Author:
    author = db.get(Author, author_id)
    if author is None:
        raise NotFoundError(f"Author {author_id} not found")
    return author


@router.get("")
def list_authors(db: DbSession, _user: CurrentUser) -> list[AuthorOut]:
    authors = db.scalars(select(Author).order_by(Author.name)).all()
    return [AuthorOut.model_validate(author) for author in authors]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_author(data: AuthorIn, db: DbSession, _admin: AdminUser) -> AuthorOut:
    author = Author(name=data.name)
    db.add(author)
    db.commit()
    return AuthorOut.model_validate(author)


@router.put("/{author_id}")
def update_author(
    author_id: int, data: AuthorIn, db: DbSession, redis: RedisClient, _admin: AdminUser
) -> AuthorOut:
    author = _get_author(db, author_id)
    author.name = data.name
    db.commit()
    invalidate_catalog(redis)
    return AuthorOut.model_validate(author)


@router.delete("/{author_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_author(author_id: int, db: DbSession, _admin: AdminUser) -> Response:
    author = _get_author(db, author_id)
    if db.scalar(select(exists().where(book_authors.c.author_id == author.id))):
        raise ConflictError("Author is assigned to books and cannot be deleted")
    db.delete(author)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
