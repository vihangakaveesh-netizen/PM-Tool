import hmac
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Query, status

from app.agents.extractor import extract_standup_updates
from app.config import get_settings
from app.deps import CurrentUser
from app.models.audit_log import AuditLog
from app.models.project import Project
from app.models.proposal import Proposal
from app.models.task import Task
from app.models.transcript import Transcript
from app.schemas.pm import (
    ProposalPublic,
    TranscriptCreate,
    TranscriptIngestResponse,
    TranscriptPublic,
    TranscriptWebhookPayload,
)

router = APIRouter()


def _transcript_public(t: Transcript) -> TranscriptPublic:
    return TranscriptPublic(
        id=str(t.id),
        project_id=t.project_id,
        title=t.title,
        meeting_date=t.meeting_date,
        raw_text=t.raw_text,
        uploaded_by=t.uploaded_by,
        extraction_mode=t.extraction_mode,
        proposal_count=t.proposal_count,
        created_at=t.created_at,
    )


def _proposal_public(p: Proposal) -> ProposalPublic:
    return ProposalPublic(
        id=str(p.id),
        project_id=p.project_id,
        transcript_id=p.transcript_id,
        task_id=p.task_id,
        task_code=p.task_code,
        task_title=p.task_title,
        speaker=p.speaker,
        evidence_quote=p.evidence_quote,
        proposed_status=p.proposed_status,
        proposed_progress=p.proposed_progress,
        blocker_note=p.blocker_note,
        confidence=p.confidence,
        match_score=p.match_score,
        status=p.status,
        reviewed_by=p.reviewed_by,
        reviewed_at=p.reviewed_at,
        created_at=p.created_at,
    )


def verify_webhook_secret(provided: str | None, configured: str) -> None:
    """Reject the request unless the provided secret matches the configured one.

    When no secret is configured the check is skipped (local/demo mode).
    Uses a constant-time comparison to avoid timing leaks.
    """
    if not configured:
        return
    if not provided or not hmac.compare_digest(
        provided.encode("utf-8"), configured.encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing webhook secret",
        )


async def _ingest_transcript(
    *,
    project_id: str,
    title: str,
    meeting_date: str,
    raw_text: str,
    actor_email: str,
    actor_name: str,
    audit_action: str,
) -> TranscriptIngestResponse:
    """Store a transcript, run the hybrid extractor and create pending proposals."""
    project = await Project.get(project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    tasks = await Task.find(Task.project_id == project_id).to_list()
    task_dicts = [
        {
            "id": str(t.id),
            "code": t.code,
            "title": t.title,
            "description": t.description,
            "assignee_name": t.assignee_name,
            "status": t.status.value,
            "actual_progress": t.actual_progress,
        }
        for t in tasks
    ]

    mode, extracted = extract_standup_updates(raw_text, task_dicts)

    transcript = Transcript(
        project_id=project_id,
        title=title.strip(),
        meeting_date=meeting_date.strip(),
        raw_text=raw_text.strip(),
        uploaded_by=actor_email,
        extraction_mode=mode,
        proposal_count=len(extracted),
    )
    await transcript.insert()

    created_proposals: list[Proposal] = []
    for item in extracted:
        prop = Proposal(
            project_id=project_id,
            transcript_id=str(transcript.id),
            task_id=item.task_id,
            task_code=item.task_code,
            task_title=item.task_title,
            speaker=item.speaker,
            evidence_quote=item.evidence_quote,
            proposed_status=item.proposed_status,
            proposed_progress=item.proposed_progress,
            blocker_note=item.blocker_note,
            confidence=item.confidence,
            match_score=item.match_score,
        )
        await prop.insert()
        created_proposals.append(prop)

    await AuditLog(
        project_id=project_id,
        actor_email=actor_email,
        actor_name=actor_name,
        action=audit_action,
        target_type="transcript",
        target_id=str(transcript.id),
        summary=f"Extracted {len(created_proposals)} proposal(s) from '{transcript.title}' via {mode}",
        before_state={},
        after_state={"proposal_count": len(created_proposals), "mode": mode},
    ).insert()

    return TranscriptIngestResponse(
        transcript=_transcript_public(transcript),
        proposals=[_proposal_public(p) for p in created_proposals],
    )


@router.get("", response_model=list[TranscriptPublic])
async def list_transcripts(
    _: CurrentUser,
    project_id: str | None = Query(default=None),
) -> list[TranscriptPublic]:
    filters: dict[str, object] = {}
    if project_id:
        filters["project_id"] = project_id
    items = await Transcript.find(filters).sort(-Transcript.created_at).to_list()
    return [_transcript_public(t) for t in items]


@router.post("", response_model=TranscriptIngestResponse, status_code=status.HTTP_201_CREATED)
async def ingest_transcript(body: TranscriptCreate, user: CurrentUser) -> TranscriptIngestResponse:
    return await _ingest_transcript(
        project_id=body.project_id,
        title=body.title,
        meeting_date=body.meeting_date,
        raw_text=body.raw_text,
        actor_email=user.email,
        actor_name=user.full_name,
        audit_action="transcript.ingested",
    )


@router.post(
    "/webhook",
    response_model=TranscriptIngestResponse,
    status_code=status.HTTP_201_CREATED,
)
async def ingest_transcript_webhook(
    body: TranscriptWebhookPayload,
    x_webhook_secret: Annotated[str | None, Header()] = None,
) -> TranscriptIngestResponse:
    """Incoming Slack/Teams-style standup webhook.

    Proposals are created as pending and still require human approval.
    """
    settings = get_settings()
    verify_webhook_secret(x_webhook_secret, settings.webhook_secret)

    source = body.source.strip()
    sender = (body.sender or "").strip()
    actor_name = f"{sender} via {source}" if sender else f"{source} webhook"

    return await _ingest_transcript(
        project_id=body.project_id.strip(),
        title=f"{source} standup webhook",
        meeting_date=datetime.now(timezone.utc).date().isoformat(),
        raw_text=body.text,
        actor_email=settings.webhook_actor_email,
        actor_name=actor_name[:160],
        audit_action="transcript.webhook_ingested",
    )
