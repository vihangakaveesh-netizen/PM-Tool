from datetime import datetime, timezone
from typing import Any

from beanie import Document
from pydantic import Field


class AuditLog(Document):
    project_id: str | None = None
    actor_email: str
    actor_name: str
    action: str
    target_type: str
    target_id: str
    summary: str
    before_state: dict[str, Any] = Field(default_factory=dict)
    after_state: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "audit_logs"
