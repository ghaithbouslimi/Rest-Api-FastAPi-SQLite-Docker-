from typing import Annotated

from fastapi import APIRouter, Depends, Response
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import DbSession
from app.api.errors import error_responses
from app.core.config import get_settings
from app.core.security import create_access_token
from app.schemas.user import Token, UserCreate, UserPrivate
from app.services import users as user_service

router = APIRouter(tags=["Authentification"])


@router.post(
    "/signup",
    response_model=UserPrivate,
    status_code=201,
    summary="Créer un compte",
    responses=error_responses(409, 422),
)
def signup(data: UserCreate, db: DbSession, response: Response):
    user = user_service.create_user(db, data)
    response.headers["Location"] = f"/users/{user.id}"
    return user


@router.post(
    "/login",
    response_model=Token,
    summary="Se connecter et obtenir un jeton JWT",
    responses=error_responses(401, 422),
)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    """Attend un **formulaire** OAuth2, et non du JSON. `username` contient l'**email**.

    Ce format permet d'utiliser le bouton **Authorize** de Swagger.
    """
    user = user_service.authenticate(db, form.username, form.password)
    return Token(
        access_token=create_access_token(user.id),
        expires_in=get_settings().access_token_expire_minutes * 60,
    )
