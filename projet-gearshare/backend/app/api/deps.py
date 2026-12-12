# app/api/deps.py
from collections.abc import Generator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models.user import User
from app.repositories.user import UserRepository
from app.services.auth import AuthService


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

DbSession = Annotated[Session, Depends(get_db)]


def get_auth_service(db: DbSession) -> AuthService:
    return AuthService(db)


# auto_error=False : sans jeton, on lève NOTRE 401 (même corps que pour un jeton invalide)
# au lieu du "Not authenticated" par défaut de FastAPI.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)

CREDENTIALS_EXCEPTION: HTTPException = HTTPException(
    status_code=401,
    detail="Identifiants invalides",
    headers={"WWW-Authenticate": "Bearer"},
)

def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    if token is None:
        raise CREDENTIALS_EXCEPTION
    try:
        user_id = decode_access_token(token)
    except (jwt.PyJWTError, KeyError, ValueError):
        raise CREDENTIALS_EXCEPTION

    user = UserRepository(db).get(user_id)
    if user is None:
        raise CREDENTIALS_EXCEPTION
    return user

CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_user_optional(
    token: Annotated[str | None, Depends(oauth2_scheme)],
    db: DbSession,
) -> User | None:
    """Identité facultative : renvoie None au lieu de lever un 401.

    Un jeton absent, illisible, mal signé ou expiré, ou un utilisateur qui n'existe plus,
    est traité comme une visite anonyme. On ne devine jamais l'identité autrement que
    par un jeton valide.
    """
    if token is None:
        return None
    try:
        user_id = decode_access_token(token)
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
    return UserRepository(db).get(user_id)

CurrentUserOptional = Annotated[User | None, Depends(get_current_user_optional)]
