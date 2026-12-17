from datetime import datetime, timezone

from beanie import Document
from pydantic import Field


class Project(Document):
    name: str
    key: str
    description: str = ""
    owner_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "projects"
