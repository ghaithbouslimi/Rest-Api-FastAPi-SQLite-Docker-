from dataclasses import dataclass

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import Project, ProjectMember, RoleCode, User
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.services.pagination import Pagination, paginate


@dataclass(frozen=True)
class ProjectFilters:
    owner_id: int | None = None
    user_id: int | None = None
    search: str | None = None


def list_projects(
    db: Session, user: User, filters: ProjectFilters, pagination: Pagination
) -> tuple[list[tuple[Project, RoleCode]], int]:
    """Liste les projets accessibles à `user`, avec son rôle dans chacun.

    Les filtres restreignent ce périmètre sans jamais l'élargir.
    """
    statement = (
        select(Project, ProjectMember.role_code)
        .outerjoin(
            ProjectMember,
            and_(ProjectMember.project_id == Project.id, ProjectMember.user_id == user.id),
        )
        .where(or_(Project.owner_id == user.id, ProjectMember.user_id.is_not(None)))
    )
    if filters.owner_id is not None:
        statement = statement.where(Project.owner_id == filters.owner_id)
    if filters.user_id is not None:
        participations = select(ProjectMember.project_id).where(
            ProjectMember.user_id == filters.user_id
        )
        statement = statement.where(
            or_(Project.owner_id == filters.user_id, Project.id.in_(participations))
        )
    if filters.search:
        statement = statement.where(Project.title.icontains(filters.search, autoescape=True))

    rows, total = paginate(
        db,
        statement,
        pagination,
        order_by=Project.id.desc(),
        options=[joinedload(Project.owner)],
    )
    # Aucune participation enregistrée : l'utilisateur est le propriétaire.
    return [(project, RoleCode(code or RoleCode.OWNER)) for project, code in rows], total


def create_project(db: Session, owner: User, data: ProjectCreate) -> Project:
    project = Project(title=data.title, description=data.description, owner_id=owner.id)
    db.add(project)
    db.commit()
    return project


def update_project(db: Session, project: Project, data: ProjectUpdate) -> Project:
    project.title = data.title
    project.description = data.description
    db.commit()
    return project


def delete_project(db: Session, project: Project) -> None:
    """Supprime le projet ; la base supprime en cascade membres, tâches et commentaires."""
    db.delete(project)
    db.commit()
