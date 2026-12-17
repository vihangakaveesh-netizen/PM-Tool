from fastapi import APIRouter

from app.deps import CurrentUser

router = APIRouter()


@router.get("")
async def list_proposals(_: CurrentUser) -> list[dict]:
    return []
