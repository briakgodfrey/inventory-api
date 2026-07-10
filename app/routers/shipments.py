from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.models.order import Order, OrderStatus, Shipment, ShipmentStatus
from app.models.user import Role
from app.schemas.order import ShipmentCreate, ShipmentRead, ShipmentUpdate

router = APIRouter(prefix="/orders/{order_id}/shipment", tags=["shipments"])


@router.post("", response_model=ShipmentRead, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(Role.OPS_LEAD))])
def create_shipment(order_id: int, payload: ShipmentCreate, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    if order.status != OrderStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot ship an order with status '{order.status.value}'",
        )
    if order.shipment is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Order already has a shipment")

    shipment = Shipment(order_id=order.id, tracking_number=payload.tracking_number)
    order.status = OrderStatus.FULFILLED
    db.add(shipment)
    db.commit()
    db.refresh(shipment)
    return shipment


@router.get("", response_model=ShipmentRead, dependencies=[Depends(require_role(Role.VIEWER))])
def get_shipment(order_id: int, db: Session = Depends(get_db)):
    shipment = db.query(Shipment).filter(Shipment.order_id == order_id).first()
    if not shipment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found")
    return shipment


@router.patch("", response_model=ShipmentRead, dependencies=[Depends(require_role(Role.OPS_LEAD))])
def update_shipment(order_id: int, payload: ShipmentUpdate, db: Session = Depends(get_db)):
    shipment = db.query(Shipment).filter(Shipment.order_id == order_id).first()
    if not shipment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found")

    shipment.status = payload.status
    shipment.tracking_number = payload.tracking_number or shipment.tracking_number
    if payload.status == ShipmentStatus.DELIVERED:
        shipment.shipped_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(shipment)
    return shipment
