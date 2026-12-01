from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.api.errors import error_responses
from app.schemas.role import RoleRead
from app.services import roles as role_service

router = APIRouter(prefix="/roles", tags=["Rôles"])


@router.get(
    "",
    response_model=list[RoleRead],
    summary="Lister les rôles",
    responses=error_responses(401),
)
def list_roles(db: DbSession, _: CurrentUser):
    return role_service.list_roles(db)
