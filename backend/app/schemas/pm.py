from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.proposal import ProposalStatus
from app.models.task import ProgressSnapshot, TaskPriority, TaskStatus


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    key: str = Field(min_length=2, max_length=10)
    description: str = ""


class ProjectPublic(BaseModel):
    id: str
    name: str
    key: str
    description: str
    owner_id: str
    created_at: datetime


class TaskCreate(BaseModel):
    project_id: str
    title: str = Field(min_length=2, max_length=200)
    description: str = ""
    assignee_name: str = ""
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    planned_progress: int = Field(default=50, ge=0, le=100)
    actual_progress: int = Field(default=0, ge=0, le=100)
    blocker: str | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    assignee_name: str | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    planned_progress: int | None = Field(default=None, ge=0, le=100)
    actual_progress: int | None = Field(default=None, ge=0, le=100)
    blocker: str | None = None


class TaskPublic(BaseModel):
    id: str
    project_id: str
    code: str
    title: str
    description: str
    assignee_name: str
    status: TaskStatus
    priority: TaskPriority
    planned_progress: int
    actual_progress: int
    blocker: str | None
    history: list[ProgressSnapshot]
    created_at: datetime
    updated_at: datetime


class TranscriptCreate(BaseModel):
    project_id: str
    title: str = Field(min_length=2, max_length=160)
    meeting_date: str = Field(min_length=4, max_length=40)
    raw_text: str = Field(min_length=10)


class TranscriptWebhookPayload(BaseModel):
    """Slack/Teams-style incoming standup message."""

    project_id: str = Field(min_length=1, max_length=64)
    source: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9 _.\-]+$")
    text: str = Field(min_length=10, max_length=20000)
    sender: str | None = Field(default=None, max_length=120)


class ProposalPublic(BaseModel):
    id: str
    project_id: str
    transcript_id: str
    task_id: str | None
    task_code: str
    task_title: str
    speaker: str
    evidence_quote: str
    proposed_status: TaskStatus
    proposed_progress: int
    blocker_note: str | None
    confidence: float
    match_score: float
    status: ProposalStatus
    reviewed_by: str | None
    reviewed_at: datetime | None
    created_at: datetime


class TranscriptPublic(BaseModel):
    id: str
    project_id: str
    title: str
    meeting_date: str
    raw_text: str
    uploaded_by: str
    extraction_mode: str
    proposal_count: int
    created_at: datetime


class TranscriptIngestResponse(BaseModel):
    transcript: TranscriptPublic
    proposals: list[ProposalPublic]


class ProposalReviewRequest(BaseModel):
    proposed_status: TaskStatus | None = None
    proposed_progress: int | None = Field(default=None, ge=0, le=100)
    blocker_note: str | None = None


class AuditLogPublic(BaseModel):
    id: str
    project_id: str | None
    actor_email: str
    actor_name: str
    action: str
    target_type: str
    target_id: str
    summary: str
    before_state: dict[str, Any]
    after_state: dict[str, Any]
    created_at: datetime
