from typing import Annotated

from fastapi import APIRouter, Query, status

from app.deps import AdminUser, CurrentUser, DbSession, RedisClient
from app.schemas import StockMovementCreate, StockMovementOut
from app.services import inventory as service

router = APIRouter(prefix="/books/{book_id}/stock-movements", tags=["inventory"])


@router.get("")
def list_movements(
    book_id: int,
    db: DbSession,
    _user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[StockMovementOut]:
    movements = service.list_movements(db, book_id, limit)
    return [StockMovementOut.model_validate(movement) for movement in movements]


@router.post("", status_code=status.HTTP_201_CREATED)
def record_movement(
    book_id: int, data: StockMovementCreate, db: DbSession, redis: RedisClient, admin: AdminUser
) -> StockMovementOut:
    movement = service.record_movement(db, redis, book_id, data, admin)
    return StockMovementOut.model_validate(movement)
