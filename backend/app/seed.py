from app.config import get_settings
from app.models.audit_log import AuditLog
from app.models.project import Project
from app.models.task import ProgressSnapshot, Task, TaskPriority, TaskStatus
from app.models.user import User, UserRole
from app.security import hash_password


async def seed_first_admin() -> None:
    settings = get_settings()
    existing = await User.find_one(User.email == settings.first_admin_email.lower())
    if existing:
        return
    await User(
        email=settings.first_admin_email.lower(),
        hashed_password=hash_password(settings.first_admin_password),
        full_name=settings.first_admin_name,
        role=UserRole.ADMIN,
    ).insert()


async def seed_demo_workspace() -> None:
    settings = get_settings()
    if not settings.seed_demo_data:
        return
    if await Project.count() > 0:
        return

    member = await User.find_one(User.email == "member@pm-tool.local")
    if member is None:
        member = User(
            email="member@pm-tool.local",
            hashed_password=hash_password("changeme"),
            full_name="Nimal Perera",
            role=UserRole.MEMBER,
        )
        await member.insert()

    admin = await User.find_one(User.email == settings.first_admin_email.lower())
    owner_id = str(admin.id) if admin else str(member.id)

    project = Project(
        name="Telco Release Automation - Q1",
        key="TEL",
        description="CR delivery, REST/SOAP endpoint validation, and CI/CD release readiness.",
        owner_id=owner_id,
    )
    await project.insert()
    pid = str(project.id)

    demo_tasks = [
        Task(
            project_id=pid,
            code="TEL-1",
            title="REST/SOAP billing gateway endpoint validation",
            description="Run automated SoapUI and Postman regression checks for CR-412.",
            assignee_name="Vihanga",
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.HIGH,
            planned_progress=80,
            actual_progress=65,
            history=[ProgressSnapshot(planned_progress=80, actual_progress=65, status=TaskStatus.IN_PROGRESS, note="Seeded")],
        ),
        Task(
            project_id=pid,
            code="TEL-2",
            title="Configure GitHub Actions serverless deploy pipeline",
            description="Automate staging deployments with smoke checks and rollback tags.",
            assignee_name="Nimal",
            status=TaskStatus.DONE,
            priority=TaskPriority.HIGH,
            planned_progress=100,
            actual_progress=100,
            history=[ProgressSnapshot(planned_progress=100, actual_progress=100, status=TaskStatus.DONE, note="Seeded")],
        ),
        Task(
            project_id=pid,
            code="TEL-3",
            title="Micro Focus Dimensions CM webhook bridge",
            description="Sync change request approvals into the internal review portal.",
            assignee_name="Kasun",
            status=TaskStatus.BLOCKED,
            priority=TaskPriority.CRITICAL,
            planned_progress=70,
            actual_progress=40,
            blocker="Waiting on firewall rule approval from Ops",
            history=[ProgressSnapshot(planned_progress=70, actual_progress=40, status=TaskStatus.BLOCKED, note="Seeded")],
        ),
        Task(
            project_id=pid,
            code="TEL-4",
            title="Dockerize local QA environment",
            description="Eliminate configuration drift across Java and Angular QA runners.",
            assignee_name="Amaya",
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.MEDIUM,
            planned_progress=60,
            actual_progress=50,
            history=[ProgressSnapshot(planned_progress=60, actual_progress=50, status=TaskStatus.IN_PROGRESS, note="Seeded")],
        ),
        Task(
            project_id=pid,
            code="TEL-5",
            title="Draft KTLO incident runbook for release handoff",
            description="Document rollback procedures and SLA escalation matrix.",
            assignee_name="Vihanga",
            status=TaskStatus.TODO,
            priority=TaskPriority.LOW,
            planned_progress=30,
            actual_progress=0,
            history=[ProgressSnapshot(planned_progress=30, actual_progress=0, status=TaskStatus.TODO, note="Seeded")],
        ),
    ]
    for task in demo_tasks:
        await task.insert()

    await AuditLog(
        project_id=pid,
        actor_email=settings.first_admin_email.lower(),
        actor_name=settings.first_admin_name,
        action="workspace.seeded",
        target_type="project",
        target_id=pid,
        summary="Initialized demo project TEL with 5 sprint tasks",
        before_state={},
        after_state={"tasks": len(demo_tasks)},
    ).insert()
