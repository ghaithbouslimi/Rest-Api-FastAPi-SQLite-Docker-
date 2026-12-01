from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Role


def list_roles(db: Session) -> list[Role]:
    return list(db.scalars(select(Role).order_by(Role.code)))
