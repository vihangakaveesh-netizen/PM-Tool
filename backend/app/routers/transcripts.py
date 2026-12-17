from fastapi import APIRouter

from app.deps import CurrentUser

router = APIRouter()


@router.get("")
async def list_transcripts(_: CurrentUser) -> list[dict]:
    return []
