from fastapi import APIRouter, HTTPException, status

from app.deps import AdminUser, CurrentUser
from app.models.project import Project
from app.schemas.pm import ProjectCreate, ProjectPublic

router = APIRouter()


def _to_public(project: Project) -> ProjectPublic:
    return ProjectPublic(
        id=str(project.id),
        name=project.name,
        key=project.key,
        description=project.description,
        owner_id=project.owner_id,
        created_at=project.created_at,
    )


@router.get("", response_model=list[ProjectPublic])
async def list_projects(_: CurrentUser) -> list[ProjectPublic]:
    projects = await Project.find_all().sort(-Project.created_at).to_list()
    return [_to_public(p) for p in projects]


@router.post("", response_model=ProjectPublic, status_code=status.HTTP_201_CREATED)
async def create_project(body: ProjectCreate, user: CurrentUser) -> ProjectPublic:
    project = Project(
        name=body.name.strip(),
        key=body.key.strip().upper(),
        description=body.description.strip(),
        owner_id=str(user.id),
    )
    await project.insert()
    return _to_public(project)


@router.get("/{project_id}", response_model=ProjectPublic)
async def get_project(project_id: str, _: CurrentUser) -> ProjectPublic:
    project = await Project.get(project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return _to_public(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: str, _: AdminUser) -> None:
    project = await Project.get(project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    await project.delete()
