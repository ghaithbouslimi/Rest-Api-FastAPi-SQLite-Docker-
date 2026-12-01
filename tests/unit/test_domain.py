"""Tests unitaires des règles métier, des schémas, de la base et des notifications."""

import logging
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError
from sqlalchemy import Engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import UTCDateTime, init_db
from app.core.permissions import Permission, is_allowed
from app.models import Project, ProjectMember, Role, RoleCode, User
from app.schemas.project import MemberCreate, ProjectUpdate
from app.schemas.user import UserCreate
from app.services.notifications import LogNotificationBackend, Notification
from app.services.pagination import Pagination


@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        (RoleCode.OWNER, {Permission.READ, Permission.EDIT, Permission.MANAGE}),
        (RoleCode.CONTRIBUTOR, {Permission.READ, Permission.EDIT}),
        (RoleCode.VISITOR, {Permission.READ}),
    ],
)
def test_permission_matrix(role, allowed):
    assert {permission for permission in Permission if is_allowed(role, permission)} == allowed


@pytest.mark.parametrize(("total", "pages"), [(0, 0), (1, 1), (10, 1), (11, 2), (20, 2)])
def test_page_count(total, pages):
    assert Pagination(page=1, size=10).count_pages(total) == pages


def test_pagination_offset():
    assert Pagination(page=3, size=10).offset == 20


def test_email_is_normalized_but_password_is_unchanged():
    user = UserCreate(email="Alice@Example.COM", full_name="  Alice  ", password="  secret  ")
    assert user.email == "alice@example.com"
    assert user.full_name == "Alice"
    assert user.password == "  secret  "


def test_owner_role_cannot_be_assigned():
    with pytest.raises(ValidationError):
        MemberCreate(email="a@example.com", role="owner")


def test_put_requires_all_fields():
    with pytest.raises(ValidationError):
        ProjectUpdate(title="Titre seul")


def test_short_secret_key_is_rejected():
    with pytest.raises(ValidationError):
        Settings(secret_key="trop-court")


def test_naive_dates_are_rejected_and_utc_is_restored():
    column_type = UTCDateTime()
    naive = datetime(2026, 1, 1)
    with pytest.raises(ValueError):
        column_type.process_bind_param(naive, None)
    assert column_type.process_result_value(naive, None) == datetime(2026, 1, 1, tzinfo=UTC)


def test_init_db_can_run_twice(db_engine: Engine):
    init_db(db_engine)
    with Session(db_engine) as session:
        assert session.scalar(select(func.count()).select_from(Role)) == len(RoleCode)


def test_foreign_keys_are_enforced(db_engine: Engine):
    with Session(db_engine) as session:
        session.add(Project(title="Orphelin", owner_id=999))
        with pytest.raises(IntegrityError):
            session.commit()


def test_database_refuses_owner_as_member_role(db_engine: Engine):
    with Session(db_engine) as session:
        user = User(email="a@example.com", full_name="A", hashed_password="x")
        session.add(user)
        session.flush()
        project = Project(title="Projet", owner_id=user.id)
        session.add(project)
        session.flush()
        session.add(ProjectMember(project_id=project.id, user_id=user.id, role_code="owner"))
        with pytest.raises(IntegrityError, match="ck_member_role"):
            session.commit()


def test_simulated_email_is_logged_on_a_single_line(caplog):
    with caplog.at_level(logging.INFO, logger="app.notifications"):
        LogNotificationBackend().send(
            Notification("a@example.com", "Titre\nFAUSSE LIGNE DE LOG", "Message")
        )
    message = caplog.messages[0]
    assert "a@example.com" in message
    assert "\n" not in message
