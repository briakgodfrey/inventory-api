"""
FastAPI dependencies for authentication and role-based access control.

`get_current_user` does the actual auth work (decode token, look up user).
`require_role` is a dependency *factory*: it returns a dependency, so routes
declare their required role declaratively, e.g.:

    @router.post("/products", dependencies=[Depends(require_role(Role.ADMIN))])

instead of every handler manually checking `if user.role != "admin": raise ...`.
That keeps authorization logic in one place and makes each route's
permission requirement visible in its signature, not buried in the body.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import Role, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# Role hierarchy: each role can do everything the roles below it can.
# ops_lead implicitly satisfies a "viewer" requirement, admin satisfies both.
_ROLE_RANK = {Role.VIEWER: 0, Role.OPS_LEAD: 1, Role.ADMIN: 2}


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    username = payload.get("sub")
    if username is None:
        raise credentials_exception

    user = db.query(User).filter(User.username == username).first()
    if user is None or not user.is_active:
        raise credentials_exception

    return user


def require_role(minimum_role: Role):
    """
    Returns a dependency that raises 403 unless the current user's role
    rank is at or above `minimum_role`. Using a rank comparison rather than
    an exact match means we don't need a separate dependency per exact role,
    and adding a new role in between existing ones doesn't require touching
    every route.
    """
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if _ROLE_RANK[current_user.role] < _ROLE_RANK[minimum_role]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {minimum_role.value} role or higher",
            )
        return current_user

    return dependency
