import csv
import io

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.deps import CurrentUser
from app.models.audit_log import AuditLog
from app.models.proposal import Proposal, ProposalStatus
from app.models.task import Task, TaskStatus
from app.schemas.pm import AuditLogPublic

router = APIRouter()


@router.get("/overview")
async def overview(
    _: CurrentUser,
    project_id: str | None = Query(default=None),
) -> dict:
    task_filter: dict[str, object] = {"project_id": project_id} if project_id else {}
    prop_filter: dict[str, object] = {"status": ProposalStatus.PENDING}
    if project_id:
        prop_filter["project_id"] = project_id

    tasks = await Task.find(task_filter).sort(Task.created_at).to_list()
    pending_proposals = await Proposal.find(prop_filter).count()

    total_tasks = len(tasks)
    completed_tasks = sum(1 for t in tasks if t.status == TaskStatus.DONE)
    blocked_tasks = sum(1 for t in tasks if t.status == TaskStatus.BLOCKED)
    avg_planned = round(sum(t.planned_progress for t in tasks) / total_tasks, 1) if total_tasks else 0.0
    avg_actual = round(sum(t.actual_progress for t in tasks) / total_tasks, 1) if total_tasks else 0.0

    counts = {s.value: 0 for s in TaskStatus}
    for t in tasks:
        counts[t.status.value] += 1

    status_breakdown = [
        {"status": "To Do", "key": "todo", "count": counts["todo"]},
        {"status": "In Progress", "key": "in_progress", "count": counts["in_progress"]},
        {"status": "Blocked", "key": "blocked", "count": counts["blocked"]},
        {"status": "Done", "key": "done", "count": counts["done"]},
    ]

    planned_vs_actual = [
        {
            "code": t.code,
            "title": t.title,
            "planned": t.planned_progress,
            "actual": t.actual_progress,
        }
        for t in tasks
    ]

    return {
        "kpis": {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "blocked_tasks": blocked_tasks,
            "pending_proposals": pending_proposals,
            "avg_planned_progress": avg_planned,
            "avg_actual_progress": avg_actual,
        },
        "status_breakdown": status_breakdown,
        "planned_vs_actual": planned_vs_actual,
    }


@router.get("/audit", response_model=list[AuditLogPublic])
async def list_audit_logs(
    _: CurrentUser,
    limit: int = Query(default=50, ge=1, le=200),
) -> list[AuditLogPublic]:
    logs = await AuditLog.find_all().sort(-AuditLog.created_at).limit(limit).to_list()
    return [
        AuditLogPublic(
            id=str(item.id),
            project_id=item.project_id,
            actor_email=item.actor_email,
            actor_name=item.actor_name,
            action=item.action,
            target_type=item.target_type,
            target_id=item.target_id,
            summary=item.summary,
            before_state=item.before_state,
            after_state=item.after_state,
            created_at=item.created_at,
        )
        for item in logs
    ]


@router.get("/export.csv")
async def export_csv(
    _: CurrentUser,
    project_id: str | None = Query(default=None),
) -> Response:
    task_filter: dict[str, object] = {"project_id": project_id} if project_id else {}
    tasks = await Task.find(task_filter).sort(Task.created_at).to_list()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["code", "title", "assignee", "status", "priority", "planned_progress", "actual_progress", "variance", "blocker"]
    )
    for t in tasks:
        writer.writerow(
            [
                t.code,
                t.title,
                t.assignee_name,
                t.status.value,
                t.priority.value,
                t.planned_progress,
                t.actual_progress,
                t.actual_progress - t.planned_progress,
                t.blocker or "",
            ]
        )

    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="pm-tool-sprint-report.csv"'},
    )
