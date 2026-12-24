"""Saved jobs, applications, alerts and notifications."""

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select, update
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, Db, owned, track
from app.api.routes.jobs import MatchBrief, _brief, load_job
from app.data.places import COUNTRY_NAMES
from app.data.roles import ROLE_BY_KEY
from app.data.skills import SKILL_BY_KEY
from app.db.base import utcnow
from app.db.models import (
    Application,
    ApplicationEvent,
    JobAlert,
    JobListing,
    MatchResult,
    Notification,
    SavedJob,
)
from app.modules.jobs.views import job_card
from app.modules.matching.service import ensure_matches

router = APIRouter(tags=["tracking"])
Status = Literal["interested", "saved", "applied", "interviewing", "offer", "rejected", "withdrawn"]


def _match(db: Db, user_id: str, job: JobListing) -> MatchBrief | None:
    row = db.get(MatchResult, (user_id, job.id))
    return _brief(row.explanation) if row else None


class SaveBody(BaseModel):
    is_target: bool = True


@router.get("/saved")
def list_saved(db: Db, user: CurrentUser) -> list[dict]:
    ensure_matches(db, user.id)
    rows = db.scalars(
        select(SavedJob).where(SavedJob.user_id == user.id).order_by(SavedJob.created_at.desc())
        .options(selectinload(SavedJob.job).selectinload(JobListing.requirements), selectinload(SavedJob.job).selectinload(JobListing.places))
    ).all()
    return [{"job": job_card(r.job), "is_target": r.is_target, "saved_at": r.created_at, "match": _match(db, user.id, r.job)} for r in rows]


@router.put("/saved/{job_id}", status_code=204)
def save_job(job_id: str, body: SaveBody, db: Db, user: CurrentUser) -> None:
    """Save a job. While it is a target it shapes the gap analysis and the learning plan."""
    load_job(db, job_id)
    row = db.get(SavedJob, (user.id, job_id))
    if row:
        row.is_target = body.is_target
    else:
        db.add(SavedJob(user_id=user.id, job_id=job_id, is_target=body.is_target))
        track(db, user.id, "job_saved")
    db.commit()


@router.delete("/saved/{job_id}", status_code=204)
def unsave_job(job_id: str, db: Db, user: CurrentUser) -> None:
    row = db.get(SavedJob, (user.id, job_id))
    if row:
        db.delete(row)
        db.commit()


class ApplicationIn(BaseModel):
    job_id: str
    status: Status = "interested"


class ApplicationUpdate(BaseModel):
    status: Status | None = None
    notes: str | None = Field(default=None, max_length=4000)


def _application_out(db: Db, row: Application) -> dict:
    return {
        "id": row.id, "job": job_card(row.job), "status": row.status, "notes": row.notes, "created_at": row.created_at, "updated_at": row.updated_at,
        "history": [{"status": e.status, "at": e.created_at} for e in row.events],
    }


@router.get("/applications")
def list_applications(db: Db, user: CurrentUser) -> list[dict]:
    rows = db.scalars(select(Application).where(Application.user_id == user.id).order_by(Application.updated_at.desc()).options(selectinload(Application.events))).all()
    return [_application_out(db, r) for r in rows]


@router.post("/applications", status_code=201)
def create_application(body: ApplicationIn, db: Db, user: CurrentUser) -> dict:
    load_job(db, body.job_id)
    if db.scalar(select(Application.id).where(Application.user_id == user.id, Application.job_id == body.job_id)):
        raise HTTPException(409, "You are already tracking this job.")
    row = Application(user_id=user.id, job_id=body.job_id, status=body.status, events=[ApplicationEvent(status=body.status)])
    db.add(row)
    track(db, user.id, "application_updated")
    db.commit()
    return _application_out(db, row)


@router.patch("/applications/{application_id}")
def update_application(application_id: str, body: ApplicationUpdate, db: Db, user: CurrentUser) -> dict:
    row = owned(db.get(Application, application_id), user)
    if body.status and body.status != row.status:
        row.status = body.status
        row.events.append(ApplicationEvent(status=body.status))
        track(db, user.id, "application_updated")
    if body.notes is not None:
        row.notes = body.notes
    db.commit()
    return _application_out(db, row)


@router.delete("/applications/{application_id}", status_code=204)
def delete_application(application_id: str, db: Db, user: CurrentUser) -> None:
    db.delete(owned(db.get(Application, application_id), user))
    db.commit()


class AlertFilters(BaseModel):
    roles: list[str] = Field(default=[], max_length=6)
    companies: list[str] = Field(default=[], max_length=20)
    skills: list[str] = Field(default=[], max_length=8)
    country: str = ""
    arrangements: list[Literal["remote", "hybrid", "onsite"]] = []
    max_years: float | None = Field(default=None, ge=0, le=40)

    @model_validator(mode="after")
    def _check(self) -> "AlertFilters":
        if any(r not in ROLE_BY_KEY for r in self.roles) or any(s not in SKILL_BY_KEY for s in self.skills) or (self.country and self.country not in COUNTRY_NAMES):
            raise ValueError("Choose values from the lists")
        return self


class AlertIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    filters: AlertFilters = AlertFilters()
    min_score: int = Field(default=50, ge=0, le=100)
    enabled: bool = True


def _alert_out(row: JobAlert) -> dict:
    return {"id": row.id, "name": row.name, "filters": row.filters, "min_score": row.min_score, "enabled": row.enabled, "checked_at": row.checked_at}


@router.get("/alerts")
def list_alerts(db: Db, user: CurrentUser) -> list[dict]:
    return [_alert_out(r) for r in db.scalars(select(JobAlert).where(JobAlert.user_id == user.id).order_by(JobAlert.created_at))]


@router.post("/alerts", status_code=201)
def create_alert(body: AlertIn, db: Db, user: CurrentUser) -> dict:
    count = db.scalar(select(func.count()).select_from(JobAlert).where(JobAlert.user_id == user.id))
    if count >= 10:
        raise HTTPException(400, "You can keep up to ten alerts. Delete one first.")
    row = JobAlert(user_id=user.id, name=body.name, filters=body.filters.model_dump(), min_score=body.min_score, enabled=body.enabled)
    db.add(row)
    db.commit()
    return _alert_out(row)


@router.put("/alerts/{alert_id}")
def update_alert(alert_id: str, body: AlertIn, db: Db, user: CurrentUser) -> dict:
    row = owned(db.get(JobAlert, alert_id), user)
    if body.enabled and not row.enabled:
        row.checked_at = utcnow()  # do not flood someone with everything found while paused
    row.name, row.filters, row.min_score, row.enabled = body.name, body.filters.model_dump(), body.min_score, body.enabled
    db.commit()
    return _alert_out(row)


@router.delete("/alerts/{alert_id}", status_code=204)
def delete_alert(alert_id: str, db: Db, user: CurrentUser) -> None:
    db.delete(owned(db.get(JobAlert, alert_id), user))
    db.commit()


@router.get("/notifications")
def list_notifications(db: Db, user: CurrentUser) -> dict:
    rows = db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.id.desc()).limit(30)).all()
    unread = db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None)))
    return {"unread": unread, "items": [{"id": n.id, "title": n.title, "body": n.body, "link": n.link, "at": n.created_at, "read": n.read_at is not None} for n in rows]}


@router.post("/notifications/read", status_code=204)
def read_notifications(db: Db, user: CurrentUser) -> None:
    db.execute(update(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None)).values(read_at=utcnow()))
    db.commit()
