"""
Database engine, session factory, and the declarative Base every model
inherits from.

We use a single shared engine per process and hand out a fresh Session per
request via `get_db` (see below), rather than one long-lived global session.
Sharing a session across requests is a classic source of subtle bugs
(stale data, cross-request state leaking), so each request gets its own.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

# `check_same_thread` is only relevant for SQLite (used in local dev/tests);
# Postgres in production ignores it via the connect_args guard below.
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


def get_db():
    """
    FastAPI dependency that yields a database session and guarantees it's
    closed afterward, even if the request raises. This is the only place
    a session should be created; routes and services receive it via
    dependency injection instead of importing SessionLocal themselves.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
