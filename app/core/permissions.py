from enum import Enum, auto

from app.models.role import RoleCode


class Permission(Enum):
    READ = auto()  # consulter le projet, ses membres, ses tâches et leurs commentaires
    EDIT = auto()  # modifier le projet, gérer ses tâches, commenter
    MANAGE = auto()  # gérer les membres, supprimer le projet


ROLE_PERMISSIONS: dict[RoleCode, frozenset[Permission]] = {
    RoleCode.OWNER: frozenset({Permission.READ, Permission.EDIT, Permission.MANAGE}),
    RoleCode.CONTRIBUTOR: frozenset({Permission.READ, Permission.EDIT}),
    RoleCode.VISITOR: frozenset({Permission.READ}),
}


def is_allowed(role: RoleCode, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS[role]
