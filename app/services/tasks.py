from dataclasses import dataclass

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import BusinessRuleError
from app.core.permissions import Permission, is_allowed
from app.models import Project, Task, TaskStatus, User
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.access import accessible_project_ids, get_role
from app.services.notifications import NotificationService
from app.services.pagination import Pagination, paginate


@dataclass(frozen=True)
class TaskFilters:
    status: TaskStatus | None = None
    assignee_id: int | None = None
    search: str | None = None


def list_tasks(
    db: Session, project: Project, filters: TaskFilters, pagination: Pagination
) -> tuple[list[Task], int]:
    """Liste les tâches du projet."""
    statement = select(Task).where(Task.project_id == project.id)
    return _filter_and_paginate(db, statement, filters, pagination)


def list_accessible_tasks(
    db: Session, user: User, filters: TaskFilters, pagination: Pagination
) -> tuple[list[Task], int]:
    """Liste les tâches de tous les projets accessibles à `user`."""
    statement = select(Task).where(Task.project_id.in_(accessible_project_ids(user)))
    return _filter_and_paginate(db, statement, filters, pagination)


def _filter_and_paginate(
    db: Session, statement: Select[tuple[Task]], filters: TaskFilters, pagination: Pagination
) -> tuple[list[Task], int]:
    if filters.status is not None:
        statement = statement.where(Task.status == filters.status)
    if filters.assignee_id is not None:
        statement = statement.where(Task.assignee_id == filters.assignee_id)
    if filters.search:
        statement = statement.where(Task.title.icontains(filters.search, autoescape=True))

    rows, total = paginate(
        db, statement, pagination, order_by=Task.id, options=[joinedload(Task.assignee)]
    )
    return [task for (task,) in rows], total


def create_task(
    db: Session,
    project: Project,
    actor: User,
    data: TaskCreate,
    notifications: NotificationService,
) -> Task:
    _check_assignee(db, project, data.assignee_id)
    task = Task(project_id=project.id, **data.model_dump())
    db.add(task)
    db.commit()
    notifications.task_assigned(task, actor)
    return task


def update_task(
    db: Session, task: Task, actor: User, data: TaskUpdate, notifications: NotificationService
) -> Task:
    _check_assignee(db, task.project, data.assignee_id)
    assignee_changed = task.assignee_id != data.assignee_id
    for field, value in data.model_dump().items():
        setattr(task, field, value)
    db.commit()
    if assignee_changed:
        notifications.task_assigned(task, actor)
    return task


def delete_task(db: Session, task: Task) -> None:
    """Supprime la tâche ; la base supprime ses commentaires en cascade."""
    db.delete(task)
    db.commit()


def _check_assignee(db: Session, project: Project, assignee_id: int | None) -> None:
    if assignee_id is None:
        return
    role = get_role(db, project, assignee_id)
    if role is None or not is_allowed(role, Permission.EDIT):
        raise BusinessRuleError(
            "La tâche ne peut être assignée qu'au propriétaire ou à un contributeur du projet.",
            code="invalid_assignee",
        )
