from datetime import datetime

from app.models.task import TaskStatus
from app.schemas.common import Description, EntityId, InputModel, LongText, OutputModel, Title
from app.schemas.user import UserPublic


class TaskCreate(InputModel):
    title: Title
    description: Description | None = None
    status: TaskStatus = TaskStatus.TODO
    assignee_id: EntityId | None = None


class TaskUpdate(InputModel):
    """Remplacement complet (PUT).

    Tous les champs sont obligatoires : oublier `assignee_id` ne peut donc pas
    désassigner la tâche par erreur. Pour la désassigner, envoyer `null`.
    """

    title: Title
    description: Description | None
    status: TaskStatus
    assignee_id: EntityId | None


class TaskRead(OutputModel):
    id: int
    project_id: int
    title: str
    description: str | None
    status: TaskStatus
    assignee: UserPublic | None
    created_at: datetime


class CommentCreate(InputModel):
    text: LongText


class CommentRead(OutputModel):
    id: int
    task_id: int
    text: str
    author: UserPublic
    created_at: datetime
