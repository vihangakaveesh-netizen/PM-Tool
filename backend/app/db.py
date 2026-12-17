from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

from app.config import get_settings
from app.models import AuditLog, Project, Proposal, Task, Transcript, User

_client: AsyncIOMotorClient | None = None


async def init_db() -> None:
    global _client
    settings = get_settings()
    _client = AsyncIOMotorClient(settings.mongodb_uri)
    await init_beanie(
        database=_client[settings.mongodb_db],
        document_models=[User, Project, Task, Transcript, Proposal, AuditLog],
    )


async def close_db() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None
