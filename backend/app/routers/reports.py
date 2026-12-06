from datetime import UTC, date, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Query

from app.deps import CurrentUser, DbSession, RedisClient
from app.errors import RuleViolationError
from app.schemas import BestsellerOut, LowStockOut, SalesSummary
from app.services import reports as service

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/summary")
def sales_summary(
    db: DbSession,
    _user: CurrentUser,
    date_from: date | None = None,
    date_to: date | None = None,
) -> SalesSummary:
    """Sales totals for an inclusive date range (UTC). Defaults to the last 30 days."""
    today = datetime.now(UTC).date()
    date_to = date_to or today
    date_from = date_from or date_to - timedelta(days=29)
    if date_from > date_to:
        raise RuleViolationError("date_from must not be after date_to")
    return service.sales_summary(db, date_from, date_to)


@router.get("/bestsellers")
def bestsellers(
    db: DbSession,
    redis: RedisClient,
    _user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
) -> list[BestsellerOut]:
    return service.bestsellers(db, redis, limit)


@router.get("/low-stock")
def low_stock(
    db: DbSession,
    _user: CurrentUser,
    threshold: Annotated[int, Query(ge=0, le=10_000)] = 5,
) -> list[LowStockOut]:
    return [LowStockOut.model_validate(book) for book in service.low_stock(db, threshold)]
