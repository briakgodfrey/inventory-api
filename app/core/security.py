"""
Password hashing and JWT helpers.

Kept separate from the auth *routes* (app/routers/auth.py) deliberately:
this module is pure logic with no knowledge of FastAPI, requests, or the
database. That separation is what makes it trivially unit-testable and
reusable if we ever add another auth entry point (e.g. an internal CLI).
"""
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# bcrypt is the industry-standard choice for password hashing: it's slow by
# design (defends against brute-force) and has a built-in, automatically
# generated per-hash salt, so we never handle salts ourselves.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: str, role: str, expires_delta: timedelta | None = None) -> str:
    """
    Build a signed JWT. `subject` is the username (stored in the standard
    `sub` claim); `role` is our own claim, checked by the RBAC dependency
    in app/core/deps.py to authorize requests without a database hit on
    every single request.
    """
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    to_encode = {"sub": subject, "role": role, "exp": expire}
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> dict | None:
    """
    Returns the decoded claims dict, or None if the token is invalid,
    tampered with, or expired. Callers treat None as "not authenticated"
    rather than distinguishing *why* it failed, both for simplicity and so
    we don't leak details (e.g. "expired" vs "bad signature") that could
    help an attacker.
    """
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        return None
