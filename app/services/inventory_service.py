"""
Inventory business logic: the only place stock levels change.

The core rule this module enforces: stock can never go negative, and a
multi-item order either fully succeeds or fully fails — there's no state
where an order is half-created with some items reserved and others not.
That's what `db.begin_nested()` / rollback below buys us.

Routers call into this module rather than manipulating Product.quantity_on_hand
directly. If you ever find yourself writing `product.quantity_on_hand -= x`
outside this file, that's a sign the change is bypassing the one place that
enforces the "never negative" invariant.
"""
from sqlalchemy.orm import Session

from app.models.inventory import Product
from app.models.order import Order, OrderItem, OrderStatus


class InsufficientStockError(Exception):
    """Raised when an order requests more stock than a product has on hand."""
    def __init__(self, sku: str, requested: int, available: int):
        self.sku = sku
        self.requested = requested
        self.available = available
        super().__init__(f"Insufficient stock for {sku}: requested {requested}, available {available}")


class ProductNotFoundError(Exception):
    """Raised when an order line item references a product_id that doesn't exist."""
    def __init__(self, product_id: int):
        self.product_id = product_id
        super().__init__(f"Product {product_id} does not exist")


def create_order_with_items(db: Session, created_by_id: int, items: list[dict]) -> Order:
    """
    Create an order and decrement stock for every line item as a single
    atomic unit. `items` is a list of {"product_id": int, "quantity": int}.

    Design decision: we lock each product row (`with_for_update`) before
    checking its quantity. Without that lock, two concurrent requests could
    both read "10 in stock", both decide their order of 8 is fine, and both
    commit, leaving quantity_on_hand at -6. The lock forces the second
    request to wait for the first transaction to finish, so it re-reads
    the *post-decrement* quantity before deciding.
    """
    order = Order(created_by_id=created_by_id, status=OrderStatus.PENDING)
    db.add(order)
    db.flush()  # assigns order.id without committing, so OrderItems can reference it

    try:
        for item in items:
            product = (
                db.query(Product)
                .filter(Product.id == item["product_id"])
                .with_for_update()
                .first()
            )
            if product is None:
                raise ProductNotFoundError(item["product_id"])

            requested = item["quantity"]
            if product.quantity_on_hand < requested:
                raise InsufficientStockError(product.sku, requested, product.quantity_on_hand)

            product.quantity_on_hand -= requested

            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=requested,
                unit_price_cents=product.unit_price_cents,  # snapshot, see models/order.py
            )
            db.add(order_item)

        db.commit()
        db.refresh(order)
        return order

    except (InsufficientStockError, ProductNotFoundError):
        db.rollback()
        raise
