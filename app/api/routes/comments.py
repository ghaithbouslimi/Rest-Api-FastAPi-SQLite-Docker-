from fastapi import APIRouter

from app.api.deps import (
    CurrentUser,
    DbSession,
    EditableTask,
    Notifications,
    PageParams,
    ReadableTask,
)
from app.api.errors import error_responses
from app.api.responses import build_page
from app.schemas.common import Page
from app.schemas.task import CommentCreate, CommentRead
from app.services import comments as comment_service

router = APIRouter(tags=["Commentaires"])


@router.get(
    "/comments",
    response_model=Page[CommentRead],
    summary="Lister les commentaires de tous ses projets",
    responses=error_responses(401, 422),
)
def list_all_comments(db: DbSession, user: CurrentUser, pagination: PageParams):
    """Renvoie uniquement les commentaires des projets auxquels vous participez."""
    comments, total = comment_service.list_accessible_comments(db, user, pagination)
    items = [CommentRead.model_validate(comment) for comment in comments]
    return build_page(items, total, pagination)


@router.get(
    "/tasks/{task_id}/comments",
    response_model=Page[CommentRead],
    summary="Lister les commentaires d'une tâche",
    responses=error_responses(401, 404, 422),
)
def list_comments(db: DbSession, access: ReadableTask, pagination: PageParams):
    """Les commentaires sont triés du plus ancien au plus récent."""
    comments, total = comment_service.list_comments(db, access.task, pagination)
    items = [CommentRead.model_validate(comment) for comment in comments]
    return build_page(items, total, pagination)


@router.post(
    "/tasks/{task_id}/comments",
    response_model=CommentRead,
    status_code=201,
    summary="Commenter une tâche (propriétaire ou contributeur)",
    responses=error_responses(401, 403, 404, 422),
)
def create_comment(
    data: CommentCreate, db: DbSession, access: EditableTask, notifications: Notifications
):
    return comment_service.create_comment(db, access.task, access.user, data, notifications)
