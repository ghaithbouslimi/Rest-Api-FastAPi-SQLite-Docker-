from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.api.deps import (
    CurrentUser,
    DbSession,
    EditableProject,
    ManageableProject,
    PageParams,
    ReadableProject,
)
from app.api.errors import error_responses
from app.api.responses import build_page, build_project
from app.models import RoleCode
from app.schemas.common import EntityId, Page
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.services import projects as project_service
from app.services.projects import ProjectFilters

router = APIRouter(prefix="/projects", tags=["Projets"])


@router.get(
    "",
    response_model=Page[ProjectRead],
    summary="Lister ses projets",
    responses=error_responses(401, 422),
)
def list_projects(
    db: DbSession,
    user: CurrentUser,
    pagination: PageParams,
    owner_id: Annotated[EntityId | None, Query(description="Propriétaire du projet")] = None,
    user_id: Annotated[
        EntityId | None, Query(description="Participant, quel que soit son rôle")
    ] = None,
    search: Annotated[
        str | None, Query(max_length=150, description="Texte contenu dans le titre")
    ] = None,
):
    """Renvoie uniquement les projets auxquels vous participez, du plus récent au plus ancien."""
    filters = ProjectFilters(owner_id=owner_id, user_id=user_id, search=search)
    results, total = project_service.list_projects(db, user, filters, pagination)
    items = [build_project(project, role) for project, role in results]
    return build_page(items, total, pagination)


@router.post(
    "",
    response_model=ProjectRead,
    status_code=201,
    summary="Créer un projet",
    responses=error_responses(401, 422),
)
def create_project(data: ProjectCreate, db: DbSession, user: CurrentUser, response: Response):
    """Le créateur devient propriétaire du projet."""
    project = project_service.create_project(db, user, data)
    response.headers["Location"] = f"/projects/{project.id}"
    return build_project(project, RoleCode.OWNER)


@router.get(
    "/{project_id}",
    response_model=ProjectRead,
    summary="Consulter un projet",
    responses=error_responses(401, 404, 422),
)
def read_project(access: ReadableProject):
    return build_project(access.project, access.role)


@router.put(
    "/{project_id}",
    response_model=ProjectRead,
    summary="Modifier un projet (propriétaire ou contributeur)",
    responses=error_responses(401, 403, 404, 422),
)
def update_project(data: ProjectUpdate, db: DbSession, access: EditableProject):
    project = project_service.update_project(db, access.project, data)
    return build_project(project, access.role)


@router.delete(
    "/{project_id}",
    status_code=204,
    summary="Supprimer un projet (propriétaire uniquement)",
    responses=error_responses(401, 403, 404, 422),
)
def delete_project(db: DbSession, access: ManageableProject) -> None:
    """Supprime aussi ses membres, ses tâches et leurs commentaires."""
    project_service.delete_project(db, access.project)
