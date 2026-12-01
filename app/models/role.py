from enum import StrEnum

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RoleCode(StrEnum):
    OWNER = "owner"
    CONTRIBUTOR = "contributor"
    VISITOR = "visitor"


ROLE_LABELS: dict[RoleCode, str] = {
    RoleCode.OWNER: "Propriétaire",
    RoleCode.CONTRIBUTOR: "Contributeur",
    RoleCode.VISITOR: "Visiteur",
}


class Role(Base):
    """Table de référence des rôles. Leurs droits sont définis dans core/permissions.py."""

    __tablename__ = "roles"

    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    label: Mapped[str] = mapped_column(String(50))
