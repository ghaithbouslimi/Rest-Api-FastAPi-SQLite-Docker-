"""Construction des réponses communes à plusieurs routes."""

from app.models import Project, RoleCode
from app.schemas.common import Page
from app.schemas.project import ProjectRead
from app.schemas.user import UserPublic
from app.services.pagination import Pagination


def build_page[T](items: list[T], total: int, pagination: Pagination) -> Page[T]:
    return Page(
        items=items,
        total=total,
        page=pagination.page,
        size=pagination.size,
        pages=pagination.count_pages(total),
    )


def build_project(project: Project, role: RoleCode) -> ProjectRead:
    return ProjectRead(
        id=project.id,
        title=project.title,
        description=project.description,
        created_at=project.created_at,
        owner=UserPublic.model_validate(project.owner),
        my_role=role,
    )
