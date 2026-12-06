from fastapi import APIRouter, Response, status
from sqlalchemy import exists, select

from app.cache import invalidate_catalog
from app.deps import AdminUser, CurrentUser, DbSession, RedisClient
from app.errors import ConflictError, NotFoundError
from app.models import Book, Category
from app.schemas import CategoryIn, CategoryOut

router = APIRouter(prefix="/categories", tags=["catalog"])


def _get_category(db: DbSession, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise NotFoundError(f"Category {category_id} not found")
    return category


def _ensure_name_free(db: DbSession, name: str, exclude_id: int | None = None) -> None:
    query = select(Category.id).where(Category.name == name)
    if exclude_id is not None:
        query = query.where(Category.id != exclude_id)
    if db.scalar(query) is not None:
        raise ConflictError(f"Category '{name}' already exists")


@router.get("")
def list_categories(db: DbSession, _user: CurrentUser) -> list[CategoryOut]:
    categories = db.scalars(select(Category).order_by(Category.name)).all()
    return [CategoryOut.model_validate(category) for category in categories]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_category(data: CategoryIn, db: DbSession, _admin: AdminUser) -> CategoryOut:
    _ensure_name_free(db, data.name)
    category = Category(name=data.name)
    db.add(category)
    db.commit()
    return CategoryOut.model_validate(category)


@router.put("/{category_id}")
def update_category(
    category_id: int, data: CategoryIn, db: DbSession, redis: RedisClient, _admin: AdminUser
) -> CategoryOut:
    category = _get_category(db, category_id)
    _ensure_name_free(db, data.name, exclude_id=category.id)
    category.name = data.name
    db.commit()
    invalidate_catalog(redis)
    return CategoryOut.model_validate(category)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, db: DbSession, _admin: AdminUser) -> Response:
    category = _get_category(db, category_id)
    if db.scalar(select(exists().where(Book.category_id == category.id))):
        raise ConflictError("Category has books and cannot be deleted")
    db.delete(category)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
