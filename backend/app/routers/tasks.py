from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query, status

from app.deps import CurrentUser
from app.models.audit_log import AuditLog
from app.models.project import Project
from app.models.task import ProgressSnapshot, Task, TaskStatus
from app.schemas.pm import TaskCreate, TaskPublic, TaskUpdate

router = APIRouter()


def _to_public(task: Task) -> TaskPublic:
    return TaskPublic(
        id=str(task.id),
        project_id=task.project_id,
        code=task.code,
        title=task.title,
        description=task.description,
        assignee_name=task.assignee_name,
        status=task.status,
        priority=task.priority,
        planned_progress=task.planned_progress,
        actual_progress=task.actual_progress,
        blocker=task.blocker,
        history=task.history,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.get("", response_model=list[TaskPublic])
async def list_tasks(
    _: CurrentUser,
    project_id: str | None = Query(default=None),
    task_status: TaskStatus | None = Query(default=None, alias="status"),
) -> list[TaskPublic]:
    filters: dict[str, object] = {}
    if project_id:
        filters["project_id"] = project_id
    if task_status:
        filters["status"] = task_status
    tasks = await Task.find(filters).sort(Task.created_at).to_list()
    return [_to_public(t) for t in tasks]


@router.post("", response_model=TaskPublic, status_code=status.HTTP_201_CREATED)
async def create_task(body: TaskCreate, user: CurrentUser) -> TaskPublic:
    project = await Project.get(body.project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    existing_count = await Task.find(Task.project_id == body.project_id).count()
    code = f"{project.key}-{existing_count + 1}"

    task = Task(
        project_id=body.project_id,
        code=code,
        title=body.title.strip(),
        description=body.description.strip(),
        assignee_name=body.assignee_name.strip(),
        status=body.status,
        priority=body.priority,
        planned_progress=body.planned_progress,
        actual_progress=body.actual_progress,
        blocker=body.blocker,
        history=[
            ProgressSnapshot(
                planned_progress=body.planned_progress,
                actual_progress=body.actual_progress,
                status=body.status,
                note="Task created",
            )
        ],
    )
    await task.insert()

    await AuditLog(
        project_id=task.project_id,
        actor_email=user.email,
        actor_name=user.full_name,
        action="task.created",
        target_type="task",
        target_id=str(task.id),
        summary=f"Created {task.code}: {task.title}",
        before_state={},
        after_state={"status": task.status.value, "actual_progress": task.actual_progress},
    ).insert()

    return _to_public(task)


@router.patch("/{task_id}", response_model=TaskPublic)
async def update_task(task_id: str, body: TaskUpdate, user: CurrentUser) -> TaskPublic:
    task = await Task.get(task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    before = {
        "status": task.status.value,
        "actual_progress": task.actual_progress,
        "blocker": task.blocker,
    }

    if body.title is not None:
        task.title = body.title.strip()
    if body.description is not None:
        task.description = body.description.strip()
    if body.assignee_name is not None:
        task.assignee_name = body.assignee_name.strip()
    if body.status is not None:
        task.status = body.status
        if body.status == TaskStatus.DONE and body.actual_progress is None:
            task.actual_progress = 100
    if body.priority is not None:
        task.priority = body.priority
    if body.planned_progress is not None:
        task.planned_progress = body.planned_progress
    if body.actual_progress is not None:
        task.actual_progress = body.actual_progress
    if body.blocker is not None:
        task.blocker = body.blocker.strip() or None

    task.updated_at = datetime.now(timezone.utc)
    task.history.append(
        ProgressSnapshot(
            planned_progress=task.planned_progress,
            actual_progress=task.actual_progress,
            status=task.status,
            note=f"Updated by {user.full_name}",
        )
    )
    await task.save()

    after = {
        "status": task.status.value,
        "actual_progress": task.actual_progress,
        "blocker": task.blocker,
    }
    await AuditLog(
        project_id=task.project_id,
        actor_email=user.email,
        actor_name=user.full_name,
        action="task.updated",
        target_type="task",
        target_id=str(task.id),
        summary=f"Updated {task.code} ({before['status']} -> {after['status']}, {after['actual_progress']}%)",
        before_state=before,
        after_state=after,
    ).insert()

    return _to_public(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: str, user: CurrentUser) -> None:
    task = await Task.get(task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    await AuditLog(
        project_id=task.project_id,
        actor_email=user.email,
        actor_name=user.full_name,
        action="task.deleted",
        target_type="task",
        target_id=str(task.id),
        summary=f"Deleted {task.code}: {task.title}",
        before_state={"status": task.status.value, "actual_progress": task.actual_progress},
        after_state={},
    ).insert()
    await task.delete()
