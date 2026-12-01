"""Moteur SQLAlchemy, sessions et initialisation du schéma."""

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.types import TypeDecorator

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Classe de base des modèles."""


class UTCDateTime(TypeDecorator[datetime]):
    """Date UTC : SQLite ne conserve pas le fuseau, on le restaure à la lecture."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Une date avec fuseau horaire est attendue.")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        return None if value is None else value.replace(tzinfo=UTC)


def utc_now() -> datetime:
    return datetime.now(UTC)


def build_engine(url: str, **kwargs: Any) -> Engine:
    """Crée un moteur SQLite qui applique les clés étrangères.

    SQLite les ignore par défaut : le PRAGMA doit être émis à chaque connexion.
    """
    # FastAPI peut exécuter dépendances et route synchrones dans des threads différents.
    engine = create_engine(url, connect_args={"check_same_thread": False}, **kwargs)

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


engine = build_engine(get_settings().database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


def get_db() -> Iterator[Session]:
    """Fournit une session par requête ; toute transaction non validée est annulée."""
    with SessionLocal() as session:
        yield session


def init_db(target: Engine) -> None:
    """Crée les tables manquantes et les rôles de référence (opération idempotente)."""
    from app.models.role import ROLE_LABELS, Role

    Base.metadata.create_all(target)
    with Session(target) as session:
        for code, label in ROLE_LABELS.items():
            session.merge(Role(code=code.value, label=label))
        session.commit()
