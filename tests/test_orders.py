import pytest

from app.models.inventory import Product, Warehouse
from app.models.user import Role
from tests.conftest import auth_header, make_user


@pytest.fixture()
def seeded_product(db_session):
    """A warehouse + product with 10 units on hand, for order tests to consume."""
    warehouse = Warehouse(name="Charlotte DC", city="Charlotte", state="NC")
    db_session.add(warehouse)
    db_session.flush()

    product = Product(sku="SKU-100", name="Widget", quantity_on_hand=10, unit_price_cents=999, warehouse_id=warehouse.id)
    db_session.add(product)
    db_session.commit()
    db_session.refresh(product)
    return product


def test_order_decrements_stock(client, db_session, seeded_product):
    make_user(db_session, "ops1", "password123", Role.OPS_LEAD)
    headers = auth_header(client, "ops1", "password123")

    response = client.post(
        "/orders",
        json={"items": [{"product_id": seeded_product.id, "quantity": 3}]},
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "pending"
    assert body["items"][0]["quantity"] == 3

    db_session.refresh(seeded_product)
    assert seeded_product.quantity_on_hand == 7


def test_order_rejects_insufficient_stock(client, db_session, seeded_product):
    make_user(db_session, "ops2", "password123", Role.OPS_LEAD)
    headers = auth_header(client, "ops2", "password123")

    response = client.post(
        "/orders",
        json={"items": [{"product_id": seeded_product.id, "quantity": 999}]},
        headers=headers,
    )
    assert response.status_code == 409

    # Stock must be unchanged — the failed order should not have partially
    # decremented anything.
    db_session.refresh(seeded_product)
    assert seeded_product.quantity_on_hand == 10


def test_order_with_multiple_items_is_all_or_nothing(client, db_session, seeded_product):
    """
    The second item in this order requests more than is available for a
    *different* product that doesn't exist (product_id 9999), so the whole
    order should fail and the first item's stock decrement should roll back.
    """
    make_user(db_session, "ops3", "password123", Role.OPS_LEAD)
    headers = auth_header(client, "ops3", "password123")

    response = client.post(
        "/orders",
        json={"items": [
            {"product_id": seeded_product.id, "quantity": 2},
            {"product_id": 9999, "quantity": 1},
        ]},
        headers=headers,
    )
    assert response.status_code == 404, response.text

    db_session.refresh(seeded_product)
    assert seeded_product.quantity_on_hand == 10, "Stock must not be decremented if any item in the order fails"


def test_viewer_cannot_create_order(client, db_session, seeded_product):
    make_user(db_session, "viewer3", "password123", Role.VIEWER)
    headers = auth_header(client, "viewer3", "password123")

    response = client.post(
        "/orders",
        json={"items": [{"product_id": seeded_product.id, "quantity": 1}]},
        headers=headers,
    )
    assert response.status_code == 403
