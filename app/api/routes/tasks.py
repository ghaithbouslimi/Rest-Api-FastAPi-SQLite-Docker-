from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import (
    CurrentUser,
    DbSession,
    EditableProject,
    EditableTask,
    Notifications,
    PageParams,
    ReadableProject,
    ReadableTask,
)
from app.api.errors import error_responses
from app.api.responses import build_page
from app.models import TaskStatus
from app.schemas.common import EntityId, Page
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from app.services import tasks as task_service
from app.services.tasks import TaskFilters

router = APIRouter(tags=["Tâches"])


def get_task_filters(
    status: Annotated[TaskStatus | None, Query(description="Statut de la tâche")] = None,
    assignee_id: Annotated[EntityId | None, Query(description="Personne assignée")] = None,
    search: Annotated[
        str | None, Query(max_length=150, description="Texte contenu dans le titre")
    ] = None,
) -> TaskFilters:
    return TaskFilters(status=status, assignee_id=assignee_id, search=search)


TaskFilterParams = Annotated[TaskFilters, Depends(get_task_filters)]


@router.get(
    "/tasks",
    response_model=Page[TaskRead],
    summary="Lister les tâches de tous ses projets",
    responses=error_responses(401, 422),
)
def list_all_tasks(
    db: DbSession, user: CurrentUser, pagination: PageParams, filters: TaskFilterParams
):
    """Renvoie uniquement les tâches des projets auxquels vous participez."""
    tasks, total = task_service.list_accessible_tasks(db, user, filters, pagination)
    return build_page([TaskRead.model_validate(task) for task in tasks], total, pagination)


@router.get(
    "/projects/{project_id}/tasks",
    response_model=Page[TaskRead],
    summary="Lister les tâches d'un projet",
    responses=error_responses(401, 404, 422),
)
def list_tasks(
    db: DbSession,
    access: ReadableProject,
    pagination: PageParams,
    filters: TaskFilterParams,
):
    tasks, total = task_service.list_tasks(db, access.project, filters, pagination)
    return build_page([TaskRead.model_validate(task) for task in tasks], total, pagination)


@router.post(
    "/projects/{project_id}/tasks",
    response_model=TaskRead,
    status_code=201,
    summary="Créer une tâche (propriétaire ou contributeur)",
    responses=error_responses(401, 403, 404, 422),
)
def create_task(
    data: TaskCreate,
    db: DbSession,
    access: EditableProject,
    notifications: Notifications,
    response: Response,
):
    """La tâche ne peut être assignée qu'au propriétaire ou à un contributeur du projet."""
    task = task_service.create_task(db, access.project, access.user, data, notifications)
    response.headers["Location"] = f"/tasks/{task.id}"
    return task


@router.get(
    "/tasks/{task_id}",
    response_model=TaskRead,
    summary="Consulter une tâche",
    responses=error_responses(401, 404, 422),
)
def read_task(access: ReadableTask):
    return access.task


@router.put(
    "/tasks/{task_id}",
    response_model=TaskRead,
    summary="Modifier une tâche (propriétaire ou contributeur)",
    responses=error_responses(401, 403, 404, 422),
)
def update_task(
    data: TaskUpdate, db: DbSession, access: EditableTask, notifications: Notifications
):
    return task_service.update_task(db, access.task, access.user, data, notifications)


@router.delete(
    "/tasks/{task_id}",
    status_code=204,
    summary="Supprimer une tâche (propriétaire ou contributeur)",
    responses=error_responses(401, 403, 404, 422),
)
def delete_task(db: DbSession, access: EditableTask) -> None:
    """Supprime aussi les commentaires de la tâche."""
    task_service.delete_task(db, access.task)
