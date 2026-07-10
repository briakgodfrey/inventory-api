from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.core.pagination import paginate
from app.models.order import Order
from app.models.user import Role, User
from app.schemas.order import OrderCreate, OrderRead, Page
from app.services.inventory_service import InsufficientStockError, ProductNotFoundError, create_order_with_items

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(Role.OPS_LEAD))])
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Creates an order and atomically reserves stock for every line item.
    Returns 409 Conflict (not 400) on insufficient stock — this is a
    correctness-of-state problem, not a malformed-request problem, and 409
    is the status code that tells a client "the request was fine, but the
    current state of the server won't allow it."
    """
    try:
        order = create_order_with_items(
            db=db,
            created_by_id=current_user.id,
            items=[item.model_dump() for item in payload.items],
        )
    except ProductNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InsufficientStockError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    return order


@router.get("", response_model=Page, dependencies=[Depends(require_role(Role.VIEWER))])
def list_orders(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Order).options(selectinload(Order.items)).order_by(Order.created_at.desc())
    result = paginate(query, page, page_size)
    result.items = [OrderRead.model_validate(o) for o in result.items]
    return result


@router.get("/{order_id}", response_model=OrderRead, dependencies=[Depends(require_role(Role.VIEWER))])
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = (
        db.query(Order)
        .options(selectinload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order
