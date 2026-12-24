from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import SESSION_COOKIE, CurrentUser, Db, MaybeUser, limit, track
from app.core.config import get_settings
from app.core.security import hash_password, hash_token, limiter, new_token, verify_password
from app.db.base import utcnow
from app.db.models import (
    AuthSession,
    CandidatePreferences,
    CandidateProfile,
    TargetRole,
    UploadedDocument,
    User,
)
from app.modules.profiles.documents import delete_stored

router = APIRouter(prefix="/auth", tags=["auth"])


class SignUp(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)

    @field_validator("name")
    @classmethod
    def _trim(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Enter your name")
        return value.strip()

    @field_validator("password")
    @classmethod
    def _not_trivial(cls, value: str) -> str:
        if len(set(value)) < 5:
            raise ValueError("Use a less predictable password")
        return value


class SignIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class PasswordConfirm(BaseModel):
    password: str = Field(max_length=128)


class PasswordChange(BaseModel):
    current: str = Field(max_length=128)
    new: str = Field(min_length=10, max_length=128)


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    role: str
    onboarded: bool


def _user_out(db: Db, user: User) -> UserOut:
    onboarded = db.scalar(select(TargetRole.id).where(TargetRole.user_id == user.id).limit(1)) is not None
    return UserOut(id=user.id, name=user.name, email=user.email, role=user.role, onboarded=onboarded)


def _start_session(db: Db, response: Response, user: User) -> None:
    settings = get_settings()
    token = new_token()
    db.execute(delete(AuthSession).where(AuthSession.expires_at < utcnow()))
    db.add(AuthSession(token_hash=hash_token(token), user_id=user.id, expires_at=utcnow() + timedelta(days=settings.session_days)))
    db.commit()
    response.set_cookie(
        SESSION_COOKIE, token, max_age=settings.session_days * 86400, httponly=True, secure=settings.is_production, samesite="lax", path="/"
    )


@router.post("/signup", status_code=201, dependencies=[limit("signup", 40, 3600)])
def sign_up(body: SignUp, response: Response, db: Db) -> UserOut:
    user = User(email=body.email.lower(), name=body.name, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists. Try signing in.") from error
    db.add_all([CandidateProfile(user_id=user.id), CandidatePreferences(user_id=user.id)])
    track(db, user.id, "signed_up")
    _start_session(db, response, user)
    return _user_out(db, user)


@router.post("/login", dependencies=[limit("login", 20, 900)])
def sign_in(body: SignIn, response: Response, db: Db) -> UserOut:
    limiter.check(f"login-email:{body.email.lower()}", 8, 900)
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not verify_password(user.password_hash if user else None, body.password) or user is None:
        raise HTTPException(401, "That email and password do not match.")
    _start_session(db, response, user)
    return _user_out(db, user)


@router.post("/logout", status_code=204)
def sign_out(response: Response, db: Db, token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None) -> None:
    if token:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == hash_token(token)))
        db.commit()
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.get("/me")
def me(user: MaybeUser, db: Db) -> UserOut | None:
    """The signed-in person, or null for a visitor."""
    return _user_out(db, user) if user else None


@router.post("/password", status_code=204, dependencies=[limit("password", 10, 900)])
def change_password(body: PasswordChange, user: CurrentUser, response: Response, db: Db) -> None:
    if not verify_password(user.password_hash, body.current):
        raise HTTPException(400, "Your current password is not correct.")
    user.password_hash = hash_password(body.new)
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))  # sign out everywhere else
    _start_session(db, response, user)


@router.post("/delete-account", status_code=204, dependencies=[limit("delete", 5, 900)])
def delete_account(body: PasswordConfirm, user: CurrentUser, response: Response, db: Db) -> None:
    """Remove the account, everything linked to it and every stored file."""
    if not verify_password(user.password_hash, body.password):
        raise HTTPException(400, "That password is not correct.")
    files = db.scalars(select(UploadedDocument.storage_key).where(UploadedDocument.user_id == user.id)).all()
    db.execute(delete(User).where(User.id == user.id))
    db.commit()
    for key in files:
        delete_stored(key)
    response.delete_cookie(SESSION_COOKIE, path="/")
