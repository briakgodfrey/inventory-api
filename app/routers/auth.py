"""
Auth routes: register a user, log in and receive a JWT.

Registration is intentionally open here (anyone can create a `viewer`
account) but the role field is accepted as-is from the request, which is a
known simplification — see the README's "Known limitations" section for
what a production version would do instead (admin-only user creation).
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.user import Token, UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == payload.username).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already registered")

    user = User(
        username=payload.username,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    Uses the standard OAuth2 password-grant form (username + password as
    form fields, not JSON) because FastAPI's built-in Swagger UI "Authorize"
    button expects exactly this shape. It's what lets you test protected
    routes directly from /docs without writing a separate client.
    """
    user = db.query(User).filter(User.username == form_data.username).first()

    # Deliberately identical error for "no such user" and "wrong password":
    # distinguishing them lets an attacker enumerate valid usernames.
    invalid_credentials = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect username or password",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise invalid_credentials

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is disabled")

    access_token = create_access_token(subject=user.username, role=user.role.value)
    return Token(access_token=access_token)
