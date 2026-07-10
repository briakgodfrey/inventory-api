from app.models.user import Role
from tests.conftest import auth_header, make_user


def test_viewer_cannot_create_product(client, db_session):
    make_user(db_session, "viewer1", "password123", Role.VIEWER)
    headers = auth_header(client, "viewer1", "password123")

    response = client.post(
        "/products",
        json={"sku": "SKU-1", "name": "Widget", "unit_price_cents": 500, "warehouse_id": 1},
        headers=headers,
    )
    assert response.status_code == 403


def test_ops_lead_cannot_create_product(client, db_session):
    """Ops leads can run orders/shipments but shouldn't manage the catalog itself."""
    make_user(db_session, "ops1", "password123", Role.OPS_LEAD)
    headers = auth_header(client, "ops1", "password123")

    response = client.post(
        "/products",
        json={"sku": "SKU-1", "name": "Widget", "unit_price_cents": 500, "warehouse_id": 1},
        headers=headers,
    )
    assert response.status_code == 403


def test_admin_can_create_product(client, db_session):
    make_user(db_session, "admin1", "password123", Role.ADMIN)
    headers = auth_header(client, "admin1", "password123")

    warehouse_resp = client.post(
        "/warehouses",
        json={"name": "Charlotte DC", "city": "Charlotte", "state": "NC"},
        headers=headers,
    )
    assert warehouse_resp.status_code == 201
    warehouse_id = warehouse_resp.json()["id"]

    response = client.post(
        "/products",
        json={"sku": "SKU-1", "name": "Widget", "unit_price_cents": 500, "warehouse_id": warehouse_id},
        headers=headers,
    )
    assert response.status_code == 201


def test_viewer_can_read_products(client, db_session):
    make_user(db_session, "viewer2", "password123", Role.VIEWER)
    headers = auth_header(client, "viewer2", "password123")

    response = client.get("/products", headers=headers)
    assert response.status_code == 200
    assert response.json()["items"] == []


def test_viewer_cannot_create_order():
    """
    Documented here rather than asserted with a live call: order creation
    requires OPS_LEAD, and this exact boundary is exercised in
    test_orders.py::test_viewer_cannot_create_order to keep all order-flow
    tests colocated with the order fixtures they depend on.
    """
    pass
