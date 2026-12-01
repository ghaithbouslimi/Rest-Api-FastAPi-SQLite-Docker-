from sqlalchemy import Select, select
from sqlalchemy.orm import Session, joinedload

from app.models import Comment, Task, User
from app.schemas.task import CommentCreate
from app.services.access import accessible_project_ids
from app.services.notifications import NotificationService
from app.services.pagination import Pagination, paginate


def list_comments(db: Session, task: Task, pagination: Pagination) -> tuple[list[Comment], int]:
    """Liste les commentaires de la tâche, du plus ancien au plus récent."""
    return _paginate(db, select(Comment).where(Comment.task_id == task.id), pagination)


def list_accessible_comments(
    db: Session, user: User, pagination: Pagination
) -> tuple[list[Comment], int]:
    """Liste les commentaires de tous les projets accessibles à `user`."""
    statement = (
        select(Comment)
        .join(Task, Task.id == Comment.task_id)
        .where(Task.project_id.in_(accessible_project_ids(user)))
    )
    return _paginate(db, statement, pagination)


def _paginate(
    db: Session, statement: Select[tuple[Comment]], pagination: Pagination
) -> tuple[list[Comment], int]:
    rows, total = paginate(
        db,
        statement,
        pagination,
        order_by=Comment.id,
        options=[joinedload(Comment.author)],
    )
    return [comment for (comment,) in rows], total


def create_comment(
    db: Session,
    task: Task,
    author: User,
    data: CommentCreate,
    notifications: NotificationService,
) -> Comment:
    comment = Comment(task_id=task.id, author_id=author.id, text=data.text)
    db.add(comment)
    db.commit()
    notifications.comment_added(task, author)
    return comment
