"""Contrôle d'accès aux projets et aux tâches."""

from dataclasses import dataclass

from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.core.permissions import Permission, is_allowed
from app.models import Project, ProjectMember, RoleCode, Task, User


@dataclass(frozen=True)
class ProjectAccess:
    """Projet auquel l'accès a été vérifié, avec le rôle de l'utilisateur."""

    project: Project
    user: User
    role: RoleCode


@dataclass(frozen=True)
class TaskAccess:
    """Tâche à laquelle l'accès a été vérifié."""

    task: Task
    user: User


def get_role(db: Session, project: Project, user_id: int) -> RoleCode | None:
    """Renvoie le rôle de l'utilisateur dans le projet, ou None s'il n'y participe pas."""
    if project.owner_id == user_id:
        return RoleCode.OWNER
    member = db.get(ProjectMember, (project.id, user_id))
    return RoleCode(member.role_code) if member else None


def accessible_project_ids(user: User) -> Select[tuple[int]]:
    """Sélectionne les projets dont l'utilisateur est propriétaire ou membre."""
    memberships = select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)
    return select(Project.id).where(or_(Project.owner_id == user.id, Project.id.in_(memberships)))


def _require(role: RoleCode, permission: Permission) -> None:
    if not is_allowed(role, permission):
        raise PermissionDeniedError("Votre rôle dans ce projet ne permet pas cette action.")


def authorize_project(
    db: Session, project_id: int, user: User, permission: Permission
) -> ProjectAccess:
    """Vérifie l'accès au projet.

    Un non-membre reçoit la même erreur 404 que si le projet n'existait pas :
    les identifiants étant séquentiels, un 403 révélerait les projets existants.
    Un membre dont le rôle est insuffisant reçoit une erreur 403.
    """
    project = db.get(Project, project_id)
    role = get_role(db, project, user.id) if project else None
    if project is None or role is None:
        raise NotFoundError("Projet introuvable.", code="project_not_found")
    _require(role, permission)
    return ProjectAccess(project=project, user=user, role=role)


def authorize_task(db: Session, task_id: int, user: User, permission: Permission) -> TaskAccess:
    """Vérifie l'accès à la tâche selon le rôle de l'utilisateur dans son projet."""
    task = db.get(Task, task_id)
    role = get_role(db, task.project, user.id) if task else None
    if task is None or role is None:
        raise NotFoundError("Tâche introuvable.", code="task_not_found")
    _require(role, permission)
    return TaskAccess(task=task, user=user)
