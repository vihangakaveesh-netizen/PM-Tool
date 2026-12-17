from fastapi import APIRouter

from app.deps import AdminUser

router = APIRouter()


@router.get("")
async def list_reports(_: AdminUser) -> list[dict]:
    return []
