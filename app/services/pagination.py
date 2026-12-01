"""Pagination des requêtes SQLAlchemy."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session
from sqlalchemy.orm.interfaces import ORMOption


@dataclass(frozen=True)
class Pagination:
    page: int = 1
    size: int = 20

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size

    def count_pages(self, total: int) -> int:
        return -(-total // self.size)  # division entière arrondie au supérieur


def paginate(
    db: Session,
    statement: Select[Any],
    pagination: Pagination,
    *,
    order_by: Any,
    options: Sequence[ORMOption] = (),
) -> tuple[Sequence[Any], int]:
    """Renvoie les lignes de la page demandée et le nombre total de résultats.

    `order_by` est obligatoire : sans tri stable, une ligne pourrait apparaître
    sur deux pages ou sur aucune.
    """
    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    rows = db.execute(
        statement.options(*options)
        .order_by(order_by)
        .offset(pagination.offset)
        .limit(pagination.size)
    ).all()
    return rows, total
