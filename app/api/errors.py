"""Traduit toutes les erreurs en réponses JSON de même format (voir ErrorResponse)."""

import logging
from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException

from app.core.exceptions import AppError
from app.schemas.common import ErrorBody, ErrorDetail, ErrorResponse

logger = logging.getLogger("app.errors")

_HTTP_MESSAGES = {
    400: "Requête invalide.",
    401: "Authentification requise.",
    404: "Ressource introuvable.",
    405: "Méthode non autorisée.",
}

_DESCRIPTIONS = {
    401: "Jeton absent, invalide ou expiré, ou identifiants incorrects",
    403: "Rôle insuffisant dans le projet",
    404: "Ressource inexistante ou inaccessible",
    409: "Conflit avec l'état actuel",
    422: "Données invalides",
}


def error_responses(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    """Documente dans Swagger les erreurs possibles d'une route."""
    return {
        code: {"model": ErrorResponse, "description": _DESCRIPTIONS[code]} for code in status_codes
    }


def _error(
    status_code: int,
    code: str,
    message: str,
    *,
    details: list[ErrorDetail] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code=code, message=message, details=details))
    return JSONResponse(
        status_code=status_code,
        content=body.model_dump(exclude_none=True),
        headers=dict(headers) if headers else None,
    )


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return _error(exc.status_code, exc.code, exc.message, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Les valeurs reçues ne sont pas renvoyées : elles peuvent contenir un mot de passe.
        details = [
            ErrorDetail(field=".".join(str(part) for part in error["loc"]), message=error["msg"])
            for error in exc.errors()
        ]
        return _error(422, "validation_error", "Données invalides.", details=details)

    @app.exception_handler(HTTPException)
    async def handle_http_exception(_: Request, exc: HTTPException) -> JSONResponse:
        code = HTTPStatus(exc.status_code).name.lower()
        message = _HTTP_MESSAGES.get(exc.status_code, str(exc.detail))
        return _error(exc.status_code, code, message, headers=exc.headers)

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(_: Request, exc: IntegrityError) -> JSONResponse:
        # Cas rare : la ressource a été modifiée ou supprimée par une requête simultanée.
        logger.warning("Contrainte d'intégrité violée : %s", exc.orig)
        return _error(409, "conflict", "L'opération entre en conflit avec une autre modification.")

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
        # La trace complète reste dans les logs ; le client ne reçoit aucun détail interne.
        logger.error("Erreur non gérée", exc_info=exc)
        return _error(500, "internal_error", "Une erreur interne est survenue.")
