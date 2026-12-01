"""Fixtures communes. Chaque test utilise sa propre base SQLite en mémoire."""

import os

# À définir avant d'importer l'application, pour ne dépendre ni du .env ni de la base locale.
os.environ["COLLAB_DATABASE_URL"] = "sqlite://"
os.environ["COLLAB_SECRET_KEY"] = "cle-de-test-uniquement-0123456789abcdef"
os.environ["COLLAB_ACCESS_TOKEN_EXPIRE_MINUTES"] = "60"

from collections.abc import Callable, Iterator  # noqa: E402
from dataclasses import dataclass  # noqa: E402

import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from pwdlib import PasswordHash  # noqa: E402
from pwdlib.hashers.argon2 import Argon2Hasher  # noqa: E402
from sqlalchemy import Engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.api.deps import get_notification_backend  # noqa: E402
from app.core import security  # noqa: E402
from app.core.database import build_engine, get_db, init_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services.notifications import Notification  # noqa: E402

PASSWORD = "motdepasse123"


@dataclass(frozen=True)
class Account:
    id: int
    email: str
    headers: dict[str, str]


@dataclass(frozen=True)
class Team:
    """Un projet et un compte pour chaque niveau d'accès."""

    project_id: int
    owner: Account
    contributor: Account
    visitor: Account
    outsider: Account


class RecordingBackend:
    """Conserve les notifications pour pouvoir les vérifier."""

    def __init__(self) -> None:
        self.sent: list[Notification] = []

    def send(self, notification: Notification) -> None:
        self.sent.append(notification)

    def recipients(self) -> list[str]:
        return [notification.recipient for notification in self.sent]


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Réduit le coût d'Argon2, volontairement élevé en production."""
    hasher = PasswordHash((Argon2Hasher(time_cost=1, memory_cost=8, parallelism=1),))
    monkeypatch.setattr(security, "_password_hash", hasher)
    monkeypatch.setattr(security, "_DUMMY_HASH", hasher.hash("mot-de-passe-factice"))


@pytest.fixture
def db_engine() -> Iterator[Engine]:
    # StaticPool : toutes les sessions partagent la connexion, donc la même base en mémoire.
    engine = build_engine("sqlite://", poolclass=StaticPool)
    init_db(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def outbox() -> RecordingBackend:
    return RecordingBackend()


@pytest.fixture
def api(db_engine: Engine, outbox: RecordingBackend) -> FastAPI:
    def override_db() -> Iterator[Session]:
        with Session(db_engine, autoflush=False) as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_notification_backend] = lambda: outbox
    return app


@pytest.fixture
def client(api: FastAPI) -> TestClient:
    return TestClient(api)


@pytest.fixture
def make_account(client: TestClient) -> Callable[[str], Account]:
    """Crée un compte et le connecte en passant par l'API."""

    def _make(name: str) -> Account:
        email = f"{name}@example.com"
        created = client.post(
            "/signup", json={"email": email, "full_name": name.title(), "password": PASSWORD}
        )
        assert created.status_code == 201, created.text
        login = client.post("/login", data={"username": email, "password": PASSWORD})
        assert login.status_code == 200, login.text
        token = login.json()["access_token"]
        return Account(created.json()["id"], email, {"Authorization": f"Bearer {token}"})

    return _make


@pytest.fixture
def team(
    client: TestClient, make_account: Callable[[str], Account], outbox: RecordingBackend
) -> Team:
    owner, contributor, visitor, outsider = (
        make_account(name) for name in ("owner", "contributor", "visitor", "outsider")
    )
    project = client.post("/projects", json={"title": "Projet"}, headers=owner.headers)
    project_id = project.json()["id"]
    for account, role in ((contributor, "contributor"), (visitor, "visitor")):
        added = client.post(
            f"/projects/{project_id}/members",
            json={"email": account.email, "role": role},
            headers=owner.headers,
        )
        assert added.status_code == 201, added.text
    outbox.sent.clear()
    return Team(project_id, owner, contributor, visitor, outsider)


@pytest.fixture
def make_task(client: TestClient, team: Team) -> Callable[..., dict]:
    def _make(title: str = "Tâche", **fields: object) -> dict:
        response = client.post(
            f"/projects/{team.project_id}/tasks",
            json={"title": title, **fields},
            headers=team.owner.headers,
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _make
