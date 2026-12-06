from fastapi import APIRouter, status
from sqlalchemy import select

from app.deps import AdminUser, DbSession
from app.errors import ConflictError, NotFoundError, RuleViolationError
from app.models import User, UserRole
from app.schemas import UserCreate, UserOut, UserUpdate
from app.security import hash_password

router = APIRouter(prefix="/users", tags=["users"])


@router.get("")
def list_users(db: DbSession, _admin: AdminUser) -> list[UserOut]:
    users = db.scalars(select(User).order_by(User.full_name)).all()
    return [UserOut.model_validate(user) for user in users]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_user(data: UserCreate, db: DbSession, _admin: AdminUser) -> UserOut:
    email = data.email.lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise ConflictError(f"User {email} already exists")
    user = User(
        email=email,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        role=data.role,
    )
    db.add(user)
    db.commit()
    return UserOut.model_validate(user)


@router.patch("/{user_id}")
def update_user(user_id: int, data: UserUpdate, db: DbSession, admin: AdminUser) -> UserOut:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError(f"User {user_id} not found")

    if user.id == admin.id and (
        data.is_active is False or (data.role is not None and data.role != UserRole.ADMIN)
    ):
        raise RuleViolationError("You cannot deactivate or demote your own account")

    if data.full_name is not None:
        user.full_name = data.full_name
    if data.password is not None:
        user.password_hash = hash_password(data.password)
    if data.role is not None:
        user.role = data.role
    if data.is_active is not None:
        user.is_active = data.is_active
    db.commit()
    return UserOut.model_validate(user)
