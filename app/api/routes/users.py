from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession, PageParams, PathId
from app.api.errors import error_responses
from app.api.responses import build_page
from app.schemas.common import Page
from app.schemas.user import UserPrivate, UserPublic
from app.services import users as user_service

router = APIRouter(prefix="/users", tags=["Utilisateurs"])


@router.get(
    "",
    response_model=Page[UserPublic],
    summary="Lister les utilisateurs",
    responses=error_responses(401, 422),
)
def list_users(db: DbSession, _: CurrentUser, pagination: PageParams):
    """Renvoie les profils publics, sans adresse email."""
    users, total = user_service.list_users(db, pagination)
    return build_page([UserPublic.model_validate(user) for user in users], total, pagination)


# À déclarer avant /{user_id}, sinon « me » serait interprété comme un identifiant.
@router.get(
    "/me",
    response_model=UserPrivate,
    summary="Consulter son profil",
    responses=error_responses(401),
)
def read_me(user: CurrentUser):
    return user


@router.get(
    "/{user_id}",
    response_model=UserPublic,
    summary="Consulter le profil public d'un utilisateur",
    responses=error_responses(401, 404, 422),
)
def read_user(user_id: PathId, db: DbSession, _: CurrentUser):
    """L'adresse email n'est jamais incluse ; la sienne est disponible sur `/users/me`."""
    return user_service.get_user(db, user_id)
