from datetime import datetime, timezone

from beanie import Document
from pydantic import Field


class Transcript(Document):
    project_id: str
    title: str
    meeting_date: str
    raw_text: str
    uploaded_by: str
    extraction_mode: str = "heuristic"
    proposal_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "transcripts"
