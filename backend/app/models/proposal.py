from datetime import datetime, timezone
from enum import Enum

from beanie import Document
from pydantic import Field

from app.models.task import TaskStatus


class ProposalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Proposal(Document):
    project_id: str
    transcript_id: str
    task_id: str | None = None
    task_code: str = ""
    task_title: str
    speaker: str
    evidence_quote: str
    proposed_status: TaskStatus
    proposed_progress: int
    blocker_note: str | None = None
    confidence: float
    match_score: float
    status: ProposalStatus = ProposalStatus.PENDING
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "proposals"
