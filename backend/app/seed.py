from app.config import get_settings
from app.models.user import User, UserRole
from app.security import hash_password


async def seed_first_admin() -> None:
    settings = get_settings()
    existing = await User.find_one(User.email == settings.first_admin_email.lower())
    if existing:
        return
    await User(
        email=settings.first_admin_email.lower(),
        hashed_password=hash_password(settings.first_admin_password),
        full_name=settings.first_admin_name,
        role=UserRole.ADMIN,
    ).insert()
