"""Operations area. Every route requires the admin role."""

from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import case, func, select

from app.api.deps import AdminUser, Db
from app.core.config import get_settings
from app.data.companies import CATEGORIES
from app.data.skills import SKILL_BY_KEY
from app.db.base import utcnow
from app.db.models import (
    Company,
    CompanyCategory,
    ErrorRecord,
    JobListing,
    JobSource,
    JobSyncRun,
    LearningResource,
    ModelCall,
    ProductEvent,
    SystemState,
    User,
)
from app.db.session import SessionLocal
from app.integrations.job_sources.adapters import PROVIDERS
from app.modules.jobs.ingest import sync_source

router = APIRouter(prefix="/admin", tags=["admin"])


def _source_out(s: JobSource) -> dict:
    provider = PROVIDERS[s.provider]
    return {
        "id": s.id, "provider": provider.name, "provider_key": s.provider, "board": s.board, "company": s.company.name if s.company else None, "enabled": s.enabled,
        "configured": provider.configured(), "interval_hours": s.interval_hours, "last_attempt_at": s.last_attempt_at, "last_success_at": s.last_success_at,
        "last_error": s.last_error, "failures": s.consecutive_failures, "docs_url": provider.docs_url,
    }


@router.get("/overview")
def overview(db: Db, _: AdminUser) -> dict:
    day, week = utcnow() - timedelta(days=1), utcnow() - timedelta(days=7)
    listing = db.execute(
        select(
            func.count(), func.sum(case((JobListing.expired_at.is_(None), 1), else_=0)), func.sum(case((JobListing.expired_at.is_not(None), 1), else_=0)),
            func.sum(case((JobListing.duplicate_of_id.is_not(None), 1), else_=0)), func.sum(case((JobListing.is_demo.is_(True), 1), else_=0)),
        )
    ).one()
    calls = db.execute(select(func.count(), func.coalesce(func.sum(ModelCall.estimated_cost_usd), 0.0), func.coalesce(func.sum(ModelCall.input_tokens + ModelCall.output_tokens), 0)).where(ModelCall.created_at >= day)).one()
    worker = db.get(SystemState, "worker_heartbeat")
    settings = get_settings()
    return {
        "users": db.scalar(select(func.count()).select_from(User)), "active_week": db.scalar(select(func.count(func.distinct(ProductEvent.user_id))).where(ProductEvent.created_at >= week)),
        "jobs": dict(zip(("total", "open", "expired", "duplicates", "demo"), (int(v or 0) for v in listing), strict=True)),
        "events_week": dict(db.execute(select(ProductEvent.name, func.count()).where(ProductEvent.created_at >= week).group_by(ProductEvent.name)).all()),
        "model": {"enabled": settings.llm_enabled, "name": settings.llm_model, "calls_today": calls[0], "cost_today": round(calls[1], 4), "tokens_today": calls[2], "daily_budget": settings.llm_daily_budget_usd},
        "errors_today": db.scalar(select(func.count()).select_from(ErrorRecord).where(ErrorRecord.created_at >= day)),
        "worker_seen_at": worker.updated_at if worker else None,
    }


@router.get("/sources")
def list_sources(db: Db, _: AdminUser) -> list[dict]:
    return [_source_out(s) for s in db.scalars(select(JobSource).order_by(JobSource.provider, JobSource.board))]


class SourceIn(BaseModel):
    provider: str
    board: str = Field(min_length=1, max_length=120)
    company: str = Field(default="", max_length=80)
    interval_hours: int = Field(default=12, ge=6, le=168)


class SourceUpdate(BaseModel):
    enabled: bool | None = None
    interval_hours: int | None = Field(default=None, ge=6, le=168)


@router.post("/sources", status_code=201)
def add_source(body: SourceIn, db: Db, _: AdminUser) -> dict:
    if body.provider not in PROVIDERS or body.provider == "demo":
        raise HTTPException(422, "Unknown provider.")
    if db.scalar(select(JobSource.id).where(JobSource.provider == body.provider, JobSource.board == body.board)):
        raise HTTPException(409, "This source already exists.")
    company = db.scalar(select(Company).where(Company.slug == body.company)) if body.company else None
    if body.company and company is None:
        raise HTTPException(422, "Add the company to the directory first.")
    if company is None and PROVIDERS[body.provider].kind == "official" and body.provider in ("lever", "ashby"):
        raise HTTPException(422, "This provider does not name the employer, so choose a company.")
    source = JobSource(provider=body.provider, board=body.board, company=company, interval_hours=body.interval_hours)
    db.add(source)
    db.commit()
    return _source_out(source)


@router.patch("/sources/{source_id}")
def update_source(source_id: int, body: SourceUpdate, db: Db, _: AdminUser) -> dict:
    source = db.get(JobSource, source_id)
    if source is None:
        raise HTTPException(404, "Not found")
    if body.enabled is not None:
        source.enabled = body.enabled
    if body.interval_hours is not None:
        source.interval_hours = body.interval_hours
    db.commit()
    return _source_out(source)


def _sync_in_background(source_id: int) -> None:
    with SessionLocal() as db:
        source = db.get(JobSource, source_id)
        if source:
            sync_source(db, source)


@router.post("/sources/{source_id}/sync", status_code=202)
def sync_now(source_id: int, db: Db, _: AdminUser, tasks: BackgroundTasks) -> dict:
    if db.get(JobSource, source_id) is None:
        raise HTTPException(404, "Not found")
    tasks.add_task(_sync_in_background, source_id)
    return {"message": "Synchronisation started."}


@router.get("/runs")
def list_runs(db: Db, _: AdminUser, failed: bool = False) -> list[dict]:
    query = select(JobSyncRun).order_by(JobSyncRun.id.desc()).limit(60)
    if failed:
        query = query.where(JobSyncRun.status == "failed")
    fields = ("id", "started_at", "finished_at", "status", "fetched", "created", "updated", "unchanged", "expired", "duplicates", "out_of_scope", "error")
    return [{f: getattr(r, f) for f in fields} | {"source": f"{PROVIDERS[r.source.provider].name}: {r.source.board}"} for r in db.scalars(query)]


@router.get("/listings")
def problem_listings(db: Db, _: AdminUser, kind: str = "duplicates") -> list[dict]:
    condition = JobListing.duplicate_of_id.is_not(None) if kind == "duplicates" else JobListing.expired_at.is_not(None)
    rows = db.scalars(select(JobListing).where(condition).order_by(JobListing.verified_at.desc()).limit(100)).all()
    return [{"id": j.id, "title": j.title, "company": j.company.name, "source": PROVIDERS[j.source.provider].name, "duplicate_of": j.duplicate_of_id, "expired_at": j.expired_at, "verified_at": j.verified_at} for j in rows]


class CompanyEdit(BaseModel):
    website: HttpUrl | None = None
    careers_url: HttpUrl | None = None
    industry: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=600)
    headquarters: str | None = Field(default=None, max_length=120)
    categories: list[str] | None = None


@router.patch("/companies/{slug}", status_code=204)
def edit_company(slug: str, body: CompanyEdit, db: Db, _: AdminUser) -> None:
    company = db.scalar(select(Company).where(Company.slug == slug))
    if company is None:
        raise HTTPException(404, "Not found")
    changes = body.model_dump(exclude_none=True, mode="json")
    categories = changes.pop("categories", None)
    if categories is not None:
        if any(c not in CATEGORIES for c in categories):
            raise HTTPException(422, "Unknown category.")
        company.categories = [CompanyCategory(category=c) for c in dict.fromkeys(categories)]
    for name, value in changes.items():
        setattr(company, name, value)
    company.verified_at = utcnow()
    db.commit()


class ResourceIn(BaseModel):
    skill: str
    title: str = Field(min_length=3, max_length=160)
    url: HttpUrl
    publisher: str = Field(min_length=2, max_length=80)
    kind: str = Field(default="documentation", max_length=20)


@router.get("/resources")
def list_resources(db: Db, _: AdminUser) -> list[dict]:
    rows = db.scalars(select(LearningResource).order_by(LearningResource.skill_key))
    return [{"id": r.id, "skill": SKILL_BY_KEY[r.skill_key].name, "title": r.title, "url": r.url, "publisher": r.publisher, "active": r.active, "checked_at": r.last_checked_at, "status": r.last_check_status} for r in rows]


@router.post("/resources", status_code=201)
def add_resource(body: ResourceIn, db: Db, _: AdminUser) -> dict:
    if body.skill not in SKILL_BY_KEY:
        raise HTTPException(422, "Unknown skill.")
    row = LearningResource(skill_key=body.skill, title=body.title, url=str(body.url), publisher=body.publisher, kind=body.kind)
    db.add(row)
    db.commit()
    return {"id": row.id}


@router.patch("/resources/{resource_id}", status_code=204)
def toggle_resource(resource_id: int, active: bool, db: Db, _: AdminUser) -> None:
    row = db.get(LearningResource, resource_id)
    if row is None:
        raise HTTPException(404, "Not found")
    row.active = active
    db.commit()


@router.get("/model-calls")
def model_calls(db: Db, _: AdminUser, problems: bool = False) -> list[dict]:
    query = select(ModelCall).order_by(ModelCall.id.desc()).limit(100)
    if problems:
        query = query.where(ModelCall.status != "ok")
    fields = ("id", "created_at", "task", "prompt_version", "provider", "model", "status", "is_fallback", "attempt", "input_tokens", "output_tokens", "estimated_cost_usd", "latency_ms", "error")
    return [{f: getattr(c, f) for f in fields} for c in db.scalars(query)]


@router.get("/errors")
def list_errors(db: Db, _: AdminUser) -> list[dict]:
    rows = db.scalars(select(ErrorRecord).order_by(ErrorRecord.id.desc()).limit(100))
    return [{"id": e.id, "at": e.created_at, "request_id": e.request_id, "location": e.location, "kind": e.kind, "detail": e.detail} for e in rows]


