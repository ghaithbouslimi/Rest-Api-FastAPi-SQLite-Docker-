"""Notifications simulées : les emails sont écrits dans les logs au lieu d'être envoyés."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from app.models import Project, ProjectMember, Task, User

logger = logging.getLogger("app.notifications")


@dataclass(frozen=True)
class Notification:
    recipient: str
    subject: str
    body: str


class NotificationBackend(Protocol):
    """Canal d'envoi. Un envoi SMTP réel n'aurait qu'à implémenter cette méthode."""

    def send(self, notification: Notification) -> None: ...


class LogNotificationBackend:
    def send(self, notification: Notification) -> None:
        # %r échappe les retours à la ligne : un titre saisi par un utilisateur
        # ne peut pas créer de fausses lignes de log.
        logger.info(
            "[EMAIL SIMULÉ] à=%s objet=%r message=%r",
            notification.recipient,
            notification.subject,
            notification.body,
        )


class NotificationService:
    """Choisit les destinataires et rédige les messages.

    À appeler après le commit. `dispatch` reçoit la fonction d'envoi et le message.
    L'API y branche BackgroundTasks pour envoyer après la réponse. Le message ne
    contient que du texte, il reste donc utilisable une fois la session fermée.
    """

    def __init__(
        self,
        backend: NotificationBackend,
        dispatch: Callable[[Callable[[Notification], None], Notification], None],
    ) -> None:
        self._backend = backend
        self._dispatch = dispatch

    def member_added(self, project: Project, member: ProjectMember) -> None:
        self._notify(
            member.user,
            f"Ajout au projet « {project.title} »",
            f"Vous avez été ajouté(e) au projet avec le rôle « {member.role_code} ».",
        )

    def task_assigned(self, task: Task, actor: User) -> None:
        if task.assignee is None or task.assignee.id == actor.id:
            return
        self._notify(
            task.assignee,
            f"Tâche assignée : « {task.title} »",
            f"{actor.full_name} vous a assigné cette tâche.",
        )

    def comment_added(self, task: Task, author: User) -> None:
        """Prévient le propriétaire et la personne assignée, sauf l'auteur, sans doublon."""
        recipients = {task.project.owner.id: task.project.owner}
        if task.assignee is not None:
            recipients[task.assignee.id] = task.assignee
        recipients.pop(author.id, None)
        for recipient in recipients.values():
            self._notify(
                recipient,
                f"Nouveau commentaire sur « {task.title} »",
                f"{author.full_name} a commenté la tâche.",
            )

    def _notify(self, recipient: User, subject: str, body: str) -> None:
        notification = Notification(recipient=recipient.email, subject=subject, body=body)
        self._dispatch(self._backend.send, notification)
