"""
User model and the Role enum used for RBAC throughout the app.

Roles, from least to most privileged:
  - viewer: read-only access to everything.
  - ops_lead: viewer permissions + can create/update orders and shipments,
              the day-to-day operational work.
  - admin: full access, including managing products, warehouses, and users.

This maps directly onto how Bria's own team is structured (ops leads handle
day-to-day fulfillment, admins own the catalog and headcount), which is why
this project models real permission boundaries instead of a flat "user".
"""
import enum

from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Role(str, enum.Enum):
    VIEWER = "viewer"
    OPS_LEAD = "ops_lead"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.VIEWER, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
