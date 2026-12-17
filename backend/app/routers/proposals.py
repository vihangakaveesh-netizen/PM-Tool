from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query, status

from app.deps import CurrentUser
from app.models.audit_log import AuditLog
from app.models.proposal import Proposal, ProposalStatus
from app.models.task import ProgressSnapshot, Task
from app.schemas.pm import ProposalPublic, ProposalReviewRequest

router = APIRouter()


def _to_public(p: Proposal) -> ProposalPublic:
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


@router.get("", response_model=list[ProposalPublic])
async def list_proposals(
    _: CurrentUser,
    project_id: str | None = Query(default=None),
    proposal_status: ProposalStatus | None = Query(default=None, alias="status"),
) -> list[ProposalPublic]:
    filters: dict[str, object] = {}
    if project_id:
        filters["project_id"] = project_id
    if proposal_status:
        filters["status"] = proposal_status
    proposals = await Proposal.find(filters).sort(-Proposal.created_at).to_list()
    return [_to_public(p) for p in proposals]


@router.post("/{proposal_id}/approve", response_model=ProposalPublic)
async def approve_proposal(
    proposal_id: str,
    user: CurrentUser,
    body: ProposalReviewRequest | None = None,
) -> ProposalPublic:
    proposal = await Proposal.get(proposal_id)
    if proposal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proposal not found")
    if proposal.status != ProposalStatus.PENDING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Proposal already reviewed")

    if body:
        if body.proposed_status is not None:
            proposal.proposed_status = body.proposed_status
        if body.proposed_progress is not None:
            proposal.proposed_progress = body.proposed_progress
        if body.blocker_note is not None:
            proposal.blocker_note = body.blocker_note.strip() or None

    before: dict[str, object] = {}
    after: dict[str, object] = {
        "status": proposal.proposed_status.value,
        "actual_progress": proposal.proposed_progress,
        "blocker": proposal.blocker_note,
    }

    if proposal.task_id:
        task = await Task.get(proposal.task_id)
        if task:
            before = {
                "status": task.status.value,
                "actual_progress": task.actual_progress,
                "blocker": task.blocker,
            }
            task.status = proposal.proposed_status
            task.actual_progress = proposal.proposed_progress
            task.blocker = proposal.blocker_note
            task.updated_at = datetime.now(timezone.utc)
            task.history.append(
                ProgressSnapshot(
                    planned_progress=task.planned_progress,
                    actual_progress=task.actual_progress,
                    status=task.status,
                    note=f"Approved AI proposal by {user.full_name}",
                )
            )
            await task.save()

    proposal.status = ProposalStatus.APPROVED
    proposal.reviewed_by = user.email
    proposal.reviewed_at = datetime.now(timezone.utc)
    await proposal.save()

    await AuditLog(
        project_id=proposal.project_id,
        actor_email=user.email,
        actor_name=user.full_name,
        action="proposal.approved",
        target_type="task",
        target_id=proposal.task_id or str(proposal.id),
        summary=f"Approved AI update for {proposal.task_code or proposal.task_title} -> {proposal.proposed_status.value} ({proposal.proposed_progress}%)",
        before_state=before,
        after_state=after,
    ).insert()

    return _to_public(proposal)


@router.post("/{proposal_id}/reject", response_model=ProposalPublic)
async def reject_proposal(proposal_id: str, user: CurrentUser) -> ProposalPublic:
    proposal = await Proposal.get(proposal_id)
    if proposal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proposal not found")
    if proposal.status != ProposalStatus.PENDING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Proposal already reviewed")

    proposal.status = ProposalStatus.REJECTED
    proposal.reviewed_by = user.email
    proposal.reviewed_at = datetime.now(timezone.utc)
    await proposal.save()

    await AuditLog(
        project_id=proposal.project_id,
        actor_email=user.email,
        actor_name=user.full_name,
        action="proposal.rejected",
        target_type="proposal",
        target_id=str(proposal.id),
        summary=f"Rejected AI update for {proposal.task_code or proposal.task_title}",
        before_state={"status": "pending"},
        after_state={"status": "rejected"},
    ).insert()

    return _to_public(proposal)
