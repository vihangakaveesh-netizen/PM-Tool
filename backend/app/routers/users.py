from fastapi import APIRouter, HTTPException, status

from app.deps import AdminUser
from app.models.user import User
from app.schemas.user import UserCreate, UserPublic, UserUpdate
from app.security import hash_password

router = APIRouter()


def _to_public(user: User) -> UserPublic:
    return UserPublic(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.get("", response_model=list[UserPublic])
async def list_users(_: AdminUser) -> list[UserPublic]:
    users = await User.find_all().to_list()
    return [_to_public(user) for user in users]


@router.post("", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def create_user(_: AdminUser, body: UserCreate) -> UserPublic:
    email = body.email.lower()
    existing = await User.find_one(User.email == email)
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    user = User(
        email=email,
        hashed_password=hash_password(body.password),
        full_name=body.full_name,
        role=body.role,
    )
    await user.insert()
    return _to_public(user)


@router.patch("/{user_id}", response_model=UserPublic)
async def update_user(_: AdminUser, user_id: str, body: UserUpdate) -> UserPublic:
    user = await User.get(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    updates = body.model_dump(exclude_unset=True)
    if "password" in updates:
        password = updates.pop("password")
        if password:
            user.hashed_password = hash_password(password)
    for field, value in updates.items():
        setattr(user, field, value)
    await user.save()
    return _to_public(user)
