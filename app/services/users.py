from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, ConflictError, NotFoundError
from app.core.security import hash_password, verify_password
from app.models import User
from app.schemas.user import UserCreate
from app.services.pagination import Pagination, paginate


def find_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.strip().lower()))


def create_user(db: Session, data: UserCreate) -> User:
    user = User(
        email=data.email,
        full_name=data.full_name,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        # La contrainte UNIQUE tranche, même si deux inscriptions sont simultanées.
        db.rollback()
        raise ConflictError(
            "Un compte existe déjà avec cette adresse email.", code="email_already_used"
        ) from exc
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = find_by_email(db, email)
    password_ok = verify_password(password, user.hashed_password if user else None)
    if user is None or not password_ok:
        # Même message dans les deux cas, pour ne pas révéler quels comptes existent.
        raise AuthenticationError("Email ou mot de passe incorrect.", code="invalid_credentials")
    return user


def list_users(db: Session, pagination: Pagination) -> tuple[list[User], int]:
    rows, total = paginate(db, select(User), pagination, order_by=User.id)
    return [user for (user,) in rows], total


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("Utilisateur introuvable.", code="user_not_found")
    return user
