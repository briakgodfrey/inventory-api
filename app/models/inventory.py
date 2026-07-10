"""
Warehouse and Product models.

Product.quantity_on_hand is the single source of truth for stock. It is
never edited directly by a route handler — only through
`services/inventory_service.py`, which wraps every change in a transaction
and enforces that stock can't go negative. That rule (deceptively simple,
frequently violated in real systems) is the main "intricacy" this project
demonstrates: it's the difference between a CRUD demo and something that
models real business constraints.
"""
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Warehouse(Base):
    __tablename__ = "warehouses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(2), nullable=False)

    products: Mapped[list["Product"]] = relationship(back_populates="warehouse")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    quantity_on_hand: Mapped[int] = mapped_column(default=0, nullable=False)
    unit_price_cents: Mapped[int] = mapped_column(nullable=False)  # cents, not float — avoids rounding bugs on money

    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"), nullable=False)
    warehouse: Mapped["Warehouse"] = relationship(back_populates="products")

    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="product")
