"""
Import every model module here so that a single `from app.models import Base`
(or importing this package at all) registers every table on Base.metadata.
This matters for Alembic's autogenerate: if a model isn't imported somewhere
before autogenerate runs, Alembic won't know it exists and will try to drop
its table.
"""
from app.core.database import Base  # noqa: F401
from app.models.user import Role, User  # noqa: F401
from app.models.inventory import Product, Warehouse  # noqa: F401
from app.models.order import Order, OrderItem, OrderStatus, Shipment, ShipmentStatus  # noqa: F401
