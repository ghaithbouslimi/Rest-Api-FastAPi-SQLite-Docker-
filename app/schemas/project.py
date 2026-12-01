from datetime import datetime
from typing import Literal

from pydantic import Field

from app.models.role import RoleCode
from app.schemas.common import Description, InputModel, NormalizedEmail, OutputModel, Title
from app.schemas.user import UserPublic

# Le rôle « owner » ne s'attribue pas : il revient au créateur du projet.
AssignableRole = Literal[RoleCode.CONTRIBUTOR, RoleCode.VISITOR]


class ProjectCreate(InputModel):
    title: Title
    description: Description | None = None


class ProjectUpdate(InputModel):
    """Remplacement complet (PUT) : tous les champs sont obligatoires."""

    title: Title
    description: Description | None


class ProjectRead(OutputModel):
    id: int
    title: str
    description: str | None
    created_at: datetime
    owner: UserPublic
    my_role: RoleCode = Field(description="Rôle de l'utilisateur connecté dans ce projet")


class MemberCreate(InputModel):
    email: NormalizedEmail
    role: AssignableRole


class MemberUpdate(InputModel):
    role: AssignableRole


class MemberRead(OutputModel):
    user: UserPublic
    role: RoleCode
    joined_at: datetime
