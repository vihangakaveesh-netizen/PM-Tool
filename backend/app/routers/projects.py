from fastapi import APIRouter, status

from app.deps import CurrentUser

router = APIRouter()


@router.get("", status_code=status.HTTP_200_OK)
async def list_projects(_: CurrentUser) -> list[dict]:
    return []
