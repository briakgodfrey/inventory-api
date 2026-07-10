"""
Application entrypoint: creates the FastAPI app and wires up routers.

Table creation via `Base.metadata.create_all` is intentionally NOT called
here. In a real project, schema changes go through Alembic migrations
(see /alembic), so the app assumes the schema already exists when it
starts, the same way it would against a real Postgres instance in staging
or production. `create_all` is only used in tests/conftest.py, against a
throwaway in-memory database.
"""
from fastapi import FastAPI

from app.core.config import settings
from app.routers import auth, orders, products, shipments, warehouses

app = FastAPI(
    title=settings.app_name,
    description=(
        "A small inventory, order, and shipment tracking API modeling real "
        "operational workflows: role-based access control, transactional "
        "stock management, and order fulfillment state machines."
    ),
    version="1.0.0",
)

app.include_router(auth.router)
app.include_router(warehouses.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(shipments.router)


@app.get("/health", tags=["health"])
def health_check():
    """Simple liveness endpoint for load balancers / uptime checks."""
    return {"status": "ok"}
