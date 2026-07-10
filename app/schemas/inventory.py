from pydantic import BaseModel, ConfigDict, Field


class WarehouseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    city: str = Field(min_length=1, max_length=100)
    state: str = Field(min_length=2, max_length=2)


class WarehouseRead(BaseModel):
    id: int
    name: str
    city: str
    state: str

    model_config = ConfigDict(from_attributes=True)


class ProductCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    quantity_on_hand: int = Field(ge=0, default=0)
    unit_price_cents: int = Field(gt=0)
    warehouse_id: int


class ProductUpdate(BaseModel):
    """
    All fields optional: this is a partial-update (PATCH) schema, not the
    same shape as create. Quantity is deliberately NOT editable here — stock
    changes only happen through the order/shipment flow in
    services/inventory_service.py, never via a direct "set the number" edit,
    so there's always an auditable reason (an order) behind a stock change.
    """
    name: str | None = Field(default=None, min_length=1, max_length=200)
    unit_price_cents: int | None = Field(default=None, gt=0)


class ProductRead(BaseModel):
    id: int
    sku: str
    name: str
    quantity_on_hand: int
    unit_price_cents: int
    warehouse_id: int

    model_config = ConfigDict(from_attributes=True)
