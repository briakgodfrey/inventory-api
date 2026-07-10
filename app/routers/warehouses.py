from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.core.pagination import paginate
from app.models.inventory import Warehouse
from app.models.user import Role
from app.schemas.inventory import WarehouseCreate, WarehouseRead
from app.schemas.order import Page

router = APIRouter(prefix="/warehouses", tags=["warehouses"])


@router.post("", response_model=WarehouseRead, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(Role.ADMIN))])
def create_warehouse(payload: WarehouseCreate, db: Session = Depends(get_db)):
    existing = db.query(Warehouse).filter(Warehouse.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Warehouse name already exists")

    warehouse = Warehouse(**payload.model_dump())
    db.add(warehouse)
    db.commit()
    db.refresh(warehouse)
    return warehouse


@router.get("", response_model=Page, dependencies=[Depends(require_role(Role.VIEWER))])
def list_warehouses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    state: str | None = Query(default=None, min_length=2, max_length=2),
    db: Session = Depends(get_db),
):
    query = db.query(Warehouse)
    if state:
        query = query.filter(Warehouse.state == state.upper())
    result = paginate(query, page, page_size)
    result.items = [WarehouseRead.model_validate(w) for w in result.items]
    return result


@router.get("/{warehouse_id}", response_model=WarehouseRead, dependencies=[Depends(require_role(Role.VIEWER))])
def get_warehouse(warehouse_id: int, db: Session = Depends(get_db)):
    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not warehouse:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Warehouse not found")
    return warehouse
