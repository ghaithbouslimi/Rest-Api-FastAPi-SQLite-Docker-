from fastapi import APIRouter

from app.api.deps import DbSession, ManageableProject, Notifications, PathId, ReadableProject
from app.api.errors import error_responses
from app.models import ProjectMember, RoleCode
from app.schemas.project import MemberCreate, MemberRead, MemberUpdate
from app.schemas.user import UserPublic
from app.services import members as member_service

router = APIRouter(prefix="/projects/{project_id}/members", tags=["Membres"])


def _build_member(member: ProjectMember) -> MemberRead:
    return MemberRead(
        user=UserPublic.model_validate(member.user),
        role=RoleCode(member.role_code),
        joined_at=member.joined_at,
    )


@router.get(
    "",
    response_model=list[MemberRead],
    summary="Lister les membres du projet",
    responses=error_responses(401, 404, 422),
)
def list_members(db: DbSession, access: ReadableProject):
    """Le propriétaire figure en premier."""
    project = access.project
    owner = MemberRead(
        user=UserPublic.model_validate(project.owner),
        role=RoleCode.OWNER,
        joined_at=project.created_at,
    )
    return [owner, *(_build_member(m) for m in member_service.list_members(db, project))]


@router.post(
    "",
    response_model=MemberRead,
    status_code=201,
    summary="Ajouter un membre (propriétaire uniquement)",
    responses=error_responses(401, 403, 404, 409, 422),
)
def add_member(
    data: MemberCreate,
    db: DbSession,
    access: ManageableProject,
    notifications: Notifications,
):
    return _build_member(member_service.add_member(db, access.project, data, notifications))


@router.put(
    "/{user_id}",
    response_model=MemberRead,
    summary="Changer le rôle d'un membre (propriétaire uniquement)",
    responses=error_responses(401, 403, 404, 422),
)
def update_member(user_id: PathId, data: MemberUpdate, db: DbSession, access: ManageableProject):
    """Un membre qui devient visiteur est désassigné de ses tâches dans ce projet."""
    return _build_member(member_service.update_member_role(db, access.project, user_id, data.role))


@router.delete(
    "/{user_id}",
    status_code=204,
    summary="Retirer un membre (propriétaire uniquement)",
    responses=error_responses(401, 403, 404, 422),
)
def remove_member(user_id: PathId, db: DbSession, access: ManageableProject) -> None:
    """Le membre est aussi désassigné de ses tâches dans ce projet."""
    member_service.remove_member(db, access.project, user_id)
