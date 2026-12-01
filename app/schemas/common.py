"""Types et schémas partagés."""

from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints

# Au-delà, SQLite ne peut pas stocker l'entier et lèverait une erreur interne.
MAX_DB_INTEGER = 2**63 - 1

EntityId = Annotated[int, Field(ge=1, le=MAX_DB_INTEGER)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]
NormalizedEmail = Annotated[EmailStr, AfterValidator(str.lower)]


class InputModel(BaseModel):
    """Corps de requête : un champ inconnu est refusé au lieu d'être ignoré."""

    model_config = ConfigDict(extra="forbid")


class OutputModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page[T](BaseModel):
    """Page de résultats."""

    items: list[T]
    total: int = Field(description="Nombre total de résultats, toutes pages confondues")
    page: int
    size: int
    pages: int = Field(description="Nombre total de pages")


class ErrorDetail(BaseModel):
    field: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] | None = None


class ErrorResponse(BaseModel):
    """Format unique de toutes les erreurs de l'API."""

    error: ErrorBody
