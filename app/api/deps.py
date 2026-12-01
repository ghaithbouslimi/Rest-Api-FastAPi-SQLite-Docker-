"""Dépendances FastAPI : session, authentification, permissions, pagination, notifications."""

from collections.abc import Callable
from typing import Annotated

from fastapi import BackgroundTasks, Depends, Path, Query
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AuthenticationError
from app.core.permissions import Permission
from app.core.security import decode_access_token
from app.models import User
from app.schemas.common import MAX_DB_INTEGER
from app.services.access import ProjectAccess, TaskAccess, authorize_project, authorize_task
from app.services.notifications import (
    LogNotificationBackend,
    NotificationBackend,
    NotificationService,
)
from app.services.pagination import Pagination

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

DbSession = Annotated[Session, Depends(get_db)]
PathId = Annotated[int, Path(ge=1, le=MAX_DB_INTEGER)]


# --- Authentification ---


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    user_id = decode_access_token(token)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise AuthenticationError("Jeton invalide ou expiré.", code="invalid_token")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


# --- Permissions ---


def require_project(permission: Permission) -> Callable[..., ProjectAccess]:
    """Crée une dépendance qui exige `permission` sur le projet `{project_id}`."""

    def dependency(project_id: PathId, db: DbSession, user: CurrentUser) -> ProjectAccess:
        return authorize_project(db, project_id, user, permission)

    return dependency


def require_task(permission: Permission) -> Callable[..., TaskAccess]:
    """Crée une dépendance qui exige `permission` sur le projet de la tâche `{task_id}`."""

    def dependency(task_id: PathId, db: DbSession, user: CurrentUser) -> TaskAccess:
        return authorize_task(db, task_id, user, permission)

    return dependency


ReadableProject = Annotated[ProjectAccess, Depends(require_project(Permission.READ))]
EditableProject = Annotated[ProjectAccess, Depends(require_project(Permission.EDIT))]
ManageableProject = Annotated[ProjectAccess, Depends(require_project(Permission.MANAGE))]
ReadableTask = Annotated[TaskAccess, Depends(require_task(Permission.READ))]
EditableTask = Annotated[TaskAccess, Depends(require_task(Permission.EDIT))]


# --- Pagination ---


def get_pagination(
    page: Annotated[int, Query(ge=1, le=1_000_000, description="Numéro de page")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Résultats par page")] = 20,
) -> Pagination:
    return Pagination(page=page, size=size)


PageParams = Annotated[Pagination, Depends(get_pagination)]


# --- Notifications ---


def get_notification_backend() -> NotificationBackend:
    return LogNotificationBackend()


def get_notifications(
    background_tasks: BackgroundTasks,
    backend: Annotated[NotificationBackend, Depends(get_notification_backend)],
) -> NotificationService:
    return NotificationService(backend, background_tasks.add_task)


Notifications = Annotated[NotificationService, Depends(get_notifications)]
