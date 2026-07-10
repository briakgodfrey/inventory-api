"""
Pydantic schemas (the API's request/response contracts) for users and auth.

Kept deliberately separate from the SQLAlchemy models in app/models/: a
schema is "what the API accepts and returns," a model is "what the
database stores." Conflating them is a common beginner shortcut that bites
you the moment you need a field in one but not the other (e.g. we never
want `hashed_password` to appear in an API response).
"""
from pydantic import BaseModel, ConfigDict, Field

from app.models.user import Role


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8)
    role: Role = Role.VIEWER


class UserRead(BaseModel):
    id: int
    username: str
    role: Role
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
