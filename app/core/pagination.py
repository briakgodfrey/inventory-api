"""
Shared pagination helper so every list endpoint paginates identically
instead of each router reinventing offset/limit math.
"""
from sqlalchemy import func
from sqlalchemy.orm import Query

from app.schemas.order import Page


def paginate(query: Query, page: int, page_size: int) -> Page:
    total = query.order_by(None).with_entities(func.count()).scalar()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return Page(items=items, total=total, page=page, page_size=page_size)
