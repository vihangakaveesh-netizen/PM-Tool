from fastapi import APIRouter, HTTPException, Query, status

from app.agents.extractor import extract_standup_updates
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
    project = await Project.get(body.project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    tasks = await Task.find(Task.project_id == body.project_id).to_list()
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

    mode, extracted = extract_standup_updates(body.raw_text, task_dicts)

    transcript = Transcript(
        project_id=body.project_id,
        title=body.title.strip(),
        meeting_date=body.meeting_date.strip(),
        raw_text=body.raw_text.strip(),
        uploaded_by=user.email,
        extraction_mode=mode,
        proposal_count=len(extracted),
    )
    await transcript.insert()

    created_proposals: list[Proposal] = []
    for item in extracted:
        prop = Proposal(
            project_id=body.project_id,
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
        project_id=body.project_id,
        actor_email=user.email,
        actor_name=user.full_name,
        action="transcript.ingested",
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
