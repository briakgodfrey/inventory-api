from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.order import OrderStatus, ShipmentStatus


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    items: list[OrderItemCreate] = Field(min_length=1)


class OrderItemRead(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price_cents: int

    model_config = ConfigDict(from_attributes=True)


class OrderRead(BaseModel):
    id: int
    status: OrderStatus
    created_at: datetime
    created_by_id: int
    items: list[OrderItemRead]

    model_config = ConfigDict(from_attributes=True)


class ShipmentCreate(BaseModel):
    tracking_number: str | None = None


class ShipmentUpdate(BaseModel):
    status: ShipmentStatus
    tracking_number: str | None = None


class ShipmentRead(BaseModel):
    id: int
    order_id: int
    status: ShipmentStatus
    tracking_number: str | None
    shipped_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel):
    """
    Generic pagination envelope. Every list endpoint returns this shape
    rather than a bare array, so clients always know the total count and
    whether more pages exist without a second request.
    """
    items: list
    total: int
    page: int
    page_size: int
