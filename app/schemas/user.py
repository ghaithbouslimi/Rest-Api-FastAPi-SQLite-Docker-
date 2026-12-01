from datetime import datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from app.schemas.common import InputModel, NormalizedEmail, OutputModel


class UserCreate(InputModel):
    email: NormalizedEmail
    full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    # Le mot de passe n'est jamais modifié : ses espaces sont significatifs.
    password: str = Field(min_length=8, max_length=128)


class UserPublic(OutputModel):
    """Profil visible par tout utilisateur connecté (sans adresse email)."""

    id: int
    full_name: str
    created_at: datetime


class UserPrivate(UserPublic):
    """Profil complet, réservé à son titulaire."""

    email: str


class Token(OutputModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Durée de validité du jeton, en secondes")
