from typing import Annotated

from fastapi import APIRouter, Query, status

from app.deps import CurrentUser, DbSession, RedisClient
from app.schemas import Page, SaleCreate, SaleFilters, SaleOut
from app.services import sales as service

router = APIRouter(prefix="/sales", tags=["sales"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_sale(data: SaleCreate, db: DbSession, redis: RedisClient, user: CurrentUser) -> SaleOut:
    return SaleOut.model_validate(service.create_sale(db, redis, data, user))


@router.get("")
def list_sales(
    filters: Annotated[SaleFilters, Query()], db: DbSession, _user: CurrentUser
) -> Page[SaleOut]:
    items, total = service.list_sales(db, filters)
    return Page[SaleOut](
        items=[SaleOut.model_validate(sale) for sale in items],
        total=total,
        page=filters.page,
        page_size=filters.page_size,
    )


@router.get("/{sale_id}")
def get_sale(sale_id: int, db: DbSession, _user: CurrentUser) -> SaleOut:
    return SaleOut.model_validate(service.get_sale(db, sale_id))
