from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import client_ip, hash_token, limiter
from app.db.base import utcnow
from app.db.models import AuthSession, ProductEvent, User
from app.db.session import get_db

SESSION_COOKIE = "careerforge_session"
Db = Annotated[Session, Depends(get_db)]


def optional_user(db: Db, token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None) -> User | None:
    if not token:
        return None
    return db.scalar(
        select(User).join(AuthSession, AuthSession.user_id == User.id).where(AuthSession.token_hash == hash_token(token), AuthSession.expires_at > utcnow())
    )


def current_user(user: Annotated[User | None, Depends(optional_user)]) -> User:
    if user is None:
        raise HTTPException(401, "Please sign in to continue.")
    return user


def admin_user(user: Annotated[User, Depends(current_user)]) -> User:
    if user.role != "admin":
        # The same answer as an unknown route, so the area is not advertised.
        raise HTTPException(404, "Not found")
    return user


MaybeUser = Annotated[User | None, Depends(optional_user)]
CurrentUser = Annotated[User, Depends(current_user)]
AdminUser = Annotated[User, Depends(admin_user)]


def limit(name: str, count: int, seconds: int):
    """Rate limit per client address."""

    def dependency(request: Request) -> None:
        limiter.check(f"{name}:{client_ip(request)}", count, seconds)

    return Depends(dependency)


def track(db: Session, user_id: str | None, name: str) -> None:
    """Count a product event. No content, search text or personal details are stored."""
    db.add(ProductEvent(user_id=user_id, name=name))


def owned(row, user: User):
    """Treat another person's record exactly like a missing one."""
    if row is None or row.user_id != user.id:
        raise HTTPException(404, "Not found")
    return row
