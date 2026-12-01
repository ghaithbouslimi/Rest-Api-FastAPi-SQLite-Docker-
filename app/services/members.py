from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import ConflictError, NotFoundError
from app.core.permissions import Permission, is_allowed
from app.models import Project, ProjectMember, RoleCode, Task
from app.schemas.project import MemberCreate
from app.services.notifications import NotificationService
from app.services.users import find_by_email


def list_members(db: Session, project: Project) -> list[ProjectMember]:
    """Liste les contributeurs et les visiteurs (le propriétaire n'y figure pas)."""
    statement = (
        select(ProjectMember)
        .where(ProjectMember.project_id == project.id)
        .options(joinedload(ProjectMember.user))
        .order_by(ProjectMember.joined_at, ProjectMember.user_id)
    )
    return list(db.scalars(statement))


def add_member(
    db: Session, project: Project, data: MemberCreate, notifications: NotificationService
) -> ProjectMember:
    user = find_by_email(db, data.email)
    if user is None:
        raise NotFoundError("Aucun compte ne correspond à cet email.", code="user_not_found")
    if user.id == project.owner_id:
        raise ConflictError(
            "Cet utilisateur est déjà propriétaire du projet.", code="already_owner"
        )

    member = ProjectMember(project_id=project.id, user_id=user.id, role_code=data.role.value)
    db.add(member)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            "Cet utilisateur est déjà membre du projet.", code="already_member"
        ) from exc
    notifications.member_added(project, member)
    return member


def update_member_role(
    db: Session, project: Project, user_id: int, role: RoleCode
) -> ProjectMember:
    member = _get_member(db, project, user_id)
    member.role_code = role.value
    if not is_allowed(role, Permission.EDIT):
        _unassign_tasks(db, project.id, user_id)
    db.commit()
    return member


def remove_member(db: Session, project: Project, user_id: int) -> None:
    member = _get_member(db, project, user_id)
    _unassign_tasks(db, project.id, user_id)
    db.delete(member)
    db.commit()


def _get_member(db: Session, project: Project, user_id: int) -> ProjectMember:
    member = db.get(ProjectMember, (project.id, user_id))
    if member is None:
        raise NotFoundError("Membre introuvable dans ce projet.", code="member_not_found")
    return member


def _unassign_tasks(db: Session, project_id: int, user_id: int) -> None:
    """Préserve la règle : une tâche n'est assignée qu'à une personne pouvant la modifier."""
    db.execute(
        update(Task)
        .where(Task.project_id == project_id, Task.assignee_id == user_id)
        .values(assignee_id=None)
    )
