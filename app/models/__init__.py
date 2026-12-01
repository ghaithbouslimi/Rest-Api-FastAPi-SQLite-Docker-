"""Modèles SQLAlchemy. Les importer ici garantit leur enregistrement dans Base.metadata."""

from app.models.comment import Comment
from app.models.project import Project, ProjectMember
from app.models.role import Role, RoleCode
from app.models.task import Task, TaskStatus
from app.models.user import User

__all__ = [
    "Comment",
    "Project",
    "ProjectMember",
    "Role",
    "RoleCode",
    "Task",
    "TaskStatus",
    "User",
]
