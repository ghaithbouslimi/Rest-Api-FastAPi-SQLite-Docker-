"""Ajoute des données de démonstration : python -m scripts.seed_demo

À réserver à un usage local : le mot de passe des comptes est public.
"""

import logging

from app.core.database import SessionLocal, engine, init_db
from app.models import RoleCode, TaskStatus
from app.schemas.project import MemberCreate, ProjectCreate
from app.schemas.task import CommentCreate, TaskCreate
from app.schemas.user import UserCreate
from app.services import comments, members, projects, tasks, users
from app.services.notifications import LogNotificationBackend, NotificationService

PASSWORD = "Demo1234!"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    init_db(engine)
    # Hors requête HTTP, les notifications sont envoyées immédiatement.
    notifications = NotificationService(
        LogNotificationBackend(), lambda send, notification: send(notification)
    )

    with SessionLocal() as db:
        if users.find_by_email(db, "owner@example.com"):
            print("Les données de démonstration existent déjà.")
            return

        owner, contributor, _visitor, _outsider = (
            users.create_user(
                db,
                UserCreate(email=f"{login}@example.com", full_name=name, password=PASSWORD),
            )
            for login, name in (
                ("owner", "Olivia Propriétaire"),
                ("contributor", "Karim Contributeur"),
                ("visitor", "Vera Visiteuse"),
                ("outsider", "Nour Non-membre"),
            )
        )
        project = projects.create_project(
            db, owner, ProjectCreate(title="Refonte du site", description="Projet de démonstration")
        )
        for email, role in (
            ("contributor@example.com", RoleCode.CONTRIBUTOR),
            ("visitor@example.com", RoleCode.VISITOR),
        ):
            members.add_member(db, project, MemberCreate(email=email, role=role), notifications)

        task = tasks.create_task(
            db,
            project,
            owner,
            TaskCreate(
                title="Créer la maquette",
                status=TaskStatus.IN_PROGRESS,
                assignee_id=contributor.id,
            ),
            notifications,
        )
        tasks.create_task(
            db, project, owner, TaskCreate(title="Rédiger les contenus"), notifications
        )
        comments.create_comment(
            db, task, contributor, CommentCreate(text="Première version prête."), notifications
        )

    print(f"\nDonnées créées. Mot de passe de tous les comptes : {PASSWORD}")
    print("Comptes : owner, contributor, visitor et outsider (@example.com)")


if __name__ == "__main__":
    main()
