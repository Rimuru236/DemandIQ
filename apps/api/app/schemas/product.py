"""Product schemas."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import Field

from apps.api.app.schemas.common import BaseSchema, PaginatedResponse


class ProductCreate(BaseSchema):
    """Product creation schema."""

    sku: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=255)
    category: str | None = Field(default=None, max_length=255)
    unit_cost: Decimal | None = Field(default=None, ge=0)
    unit_price: Decimal | None = Field(default=None, ge=0)
    lead_time_days: int = Field(default=0, ge=0)
    min_order_qty: Decimal = Field(default=Decimal("0"), ge=0)
    pack_size: Decimal | None = Field(default=None, gt=0)


class ProductUpdate(BaseSchema):
    """Product update schema."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    category: str | None = Field(default=None, max_length=255)
    unit_cost: Decimal | None = Field(default=None, ge=0)
    unit_price: Decimal | None = Field(default=None, ge=0)
    lead_time_days: int | None = Field(default=None, ge=0)
    min_order_qty: Decimal | None = Field(default=None, ge=0)
    pack_size: Decimal | None = Field(default=None, gt=0)
    active: bool | None = None


class ProductResponse(BaseSchema):
    """Product response schema."""

    id: UUID
    sku: str
    name: str
    category: str | None
    unit_cost: Decimal | None
    unit_price: Decimal | None
    lead_time_days: int
    min_order_qty: Decimal
    pack_size: Decimal | None
    active: bool
    created_at: datetime


class ProductListResponse(PaginatedResponse[ProductResponse]):
    """Paginated product list response."""

    pass


class ProductStockResponse(ProductResponse):
    """Product with current stock information."""

    current_stock: Decimal | None = None
    on_order: Decimal | None = None
    last_sale_date: datetime | None = None
