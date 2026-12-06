from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

from app.models import MovementReason, UserRole

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Password = Annotated[str, Field(min_length=8, max_length=128)]
Money = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]


def normalize_isbn(value: str) -> str:
    """Accept ISBN-10 or ISBN-13 with optional hyphens/spaces; return the bare digits."""
    isbn = value.replace("-", "").replace(" ", "").upper()
    if len(isbn) == 13 and isbn.isdigit():
        checksum = sum(int(digit) * (1 if i % 2 == 0 else 3) for i, digit in enumerate(isbn))
        if checksum % 10 == 0:
            return isbn
    elif len(isbn) == 10 and isbn[:9].isdigit() and (isbn[9].isdigit() or isbn[9] == "X"):
        digits = [10 if char == "X" else int(char) for char in isbn]
        if sum(digit * (10 - i) for i, digit in enumerate(digits)) % 11 == 0:
            return isbn
    raise ValueError("Invalid ISBN-10 or ISBN-13")


Isbn = Annotated[str, AfterValidator(normalize_isbn)]


class OrmModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page[T](BaseModel):
    items: list[T]
    total: int
    page: int
    page_size: int


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserBrief(OrmModel):
    id: int
    full_name: str


class UserOut(OrmModel):
    id: int
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime


class UserCreate(BaseModel):
    email: EmailStr
    full_name: Name
    password: Password
    role: UserRole = UserRole.SELLER


class UserUpdate(BaseModel):
    full_name: Name | None = None
    password: Password | None = None
    role: UserRole | None = None
    is_active: bool | None = None


class AuthorIn(BaseModel):
    name: Name


class AuthorOut(OrmModel):
    id: int
    name: str


class CategoryIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class CategoryOut(OrmModel):
    id: int
    name: str


class BookCreate(BaseModel):
    isbn: Isbn
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    description: Annotated[str, Field(max_length=5000)] = ""
    price: Money
    publication_year: Annotated[int, Field(ge=1450, le=2100)] | None = None
    category_id: int | None = None
    author_ids: list[int] = []


class BookUpdate(BaseModel):
    isbn: Isbn | None = None
    title: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
        | None
    ) = None
    description: Annotated[str, Field(max_length=5000)] | None = None
    price: Money | None = None
    publication_year: Annotated[int, Field(ge=1450, le=2100)] | None = None
    category_id: int | None = None
    author_ids: list[int] | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def reject_null_for_required_fields(self) -> "BookUpdate":
        nullable = {"publication_year", "category_id"}
        for field in self.model_fields_set - nullable:
            if getattr(self, field) is None:
                raise ValueError(f"{field} must not be null")
        return self


class BookOut(OrmModel):
    id: int
    isbn: str
    title: str
    description: str
    price: Decimal
    publication_year: int | None
    category: CategoryOut | None
    authors: list[AuthorOut]
    stock_quantity: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


BookSort = Literal["title", "-title", "price", "-price", "stock", "-stock", "newest"]


class BookFilters(BaseModel):
    q: Annotated[str, Field(max_length=200)] = ""
    category_id: int | None = None
    include_inactive: bool = False
    sort: BookSort = "title"
    page: Annotated[int, Field(ge=1)] = 1
    page_size: Annotated[int, Field(ge=1, le=100)] = 20


class StockMovementCreate(BaseModel):
    reason: Literal[MovementReason.DELIVERY, MovementReason.ADJUSTMENT]
    change: Annotated[int, Field(ge=-100_000, le=100_000)]
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)] = ""

    @model_validator(mode="after")
    def check_change(self) -> "StockMovementCreate":
        if self.change == 0:
            raise ValueError("Change must not be zero")
        if self.reason == MovementReason.DELIVERY and self.change < 0:
            raise ValueError("A delivery must increase the stock")
        return self


class StockMovementOut(OrmModel):
    id: int
    book_id: int
    change: int
    reason: MovementReason
    note: str
    sale_id: int | None
    user: UserBrief
    created_at: datetime


class SaleItemIn(BaseModel):
    book_id: int
    quantity: Annotated[int, Field(ge=1, le=1000)]


class SaleCreate(BaseModel):
    items: Annotated[list[SaleItemIn], Field(min_length=1, max_length=100)]


class SaleBook(OrmModel):
    id: int
    isbn: str
    title: str


class SaleItemOut(OrmModel):
    book: SaleBook
    quantity: int
    unit_price: Decimal


class SaleOut(OrmModel):
    id: int
    seller: UserBrief
    total: Decimal
    created_at: datetime
    items: list[SaleItemOut]


class SaleFilters(BaseModel):
    date_from: date | None = None
    date_to: date | None = None
    page: Annotated[int, Field(ge=1)] = 1
    page_size: Annotated[int, Field(ge=1, le=100)] = 20


class SalesSummary(BaseModel):
    date_from: date
    date_to: date
    sales_count: int
    items_sold: int
    revenue: Decimal


class BestsellerOut(BaseModel):
    book: SaleBook
    quantity_sold: int


class LowStockOut(OrmModel):
    id: int
    isbn: str
    title: str
    stock_quantity: int
