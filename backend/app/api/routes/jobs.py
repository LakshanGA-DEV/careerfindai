from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import Select, and_, exists, func, or_, select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, Db, MaybeUser, limit, track
from app.data.places import COUNTRY_NAMES, codes_covering
from app.data.roles import ROLE_BY_KEY
from app.db.models import (
    Application,
    CandidatePreferences,
    Company,
    CompanyCategory,
    JobListing,
    JobPlace,
    JobSkillRequirement,
    JobSource,
    MatchResult,
    SavedJob,
)
from app.integrations.job_sources.adapters import PROVIDERS
from app.integrations.job_sources.base import ProviderError
from app.modules.jobs.ingest import open_job_count, still_open, verify_listing
from app.modules.jobs.market import market
from app.modules.jobs.views import JobCard, JobDetail, job_card, job_detail
from app.modules.learning import estimator
from app.modules.learning.gaps import analyse
from app.modules.matching.insight import boosts, skill_impact
from app.modules.matching.service import ensure_matches, load_candidate, match_job, to_engine_job

router = APIRouter(tags=["jobs"])
PAGE = 20


class MatchBrief(BaseModel):
    score: int
    readiness: str
    readiness_reason: str
    eligibility: str
    confidence: str
    coverage: int | None
    matched: list[str]
    missing: list[str]


class MatchedJob(BaseModel):
    job: JobCard
    match: MatchBrief
    saved: bool
    application: str | None


class JobPage(BaseModel):
    items: list[JobCard]
    total: int
    page: int
    pages: int


class MatchPage(BaseModel):
    items: list[MatchedJob]
    total: int
    page: int
    pages: int
    counts: dict[str, int]
    region_applied: bool


class Filters:
    def __init__(
        self,
        q: Annotated[str, Query(max_length=80)] = "",
        role: Annotated[list[str] | None, Query()] = None,
        country: Annotated[str, Query(max_length=2)] = "",
        city: Annotated[str, Query(max_length=80)] = "",
        arrangement: Annotated[list[Literal["remote", "hybrid", "onsite"]] | None, Query()] = None,
        max_years: Annotated[float | None, Query(ge=0, le=40)] = None,
        skill: Annotated[list[str] | None, Query()] = None,
        category: Annotated[str, Query(max_length=30)] = "",
        company: Annotated[str, Query(max_length=80)] = "",
    ):
        self.q, self.role, self.country, self.city = q.strip(), role, country, city
        self.arrangement, self.max_years, self.skill = arrangement, max_years, skill or []
        self.category, self.company = category, company

    def apply(self, query: Select) -> Select:
        query = query.where(still_open())
        if self.q:
            pattern = "%" + self.q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            query = query.where(or_(JobListing.title.ilike(pattern, escape="\\"), Company.name.ilike(pattern, escape="\\")))
        if self.role:
            query = query.where(JobListing.role_key.in_(self.role))
        if self.country or self.city:
            place = [JobPlace.job_id == JobListing.id]
            if self.country:
                place.append(JobPlace.country.in_(codes_covering(self.country)))
            if self.city:
                place.append(JobPlace.city == self.city)
            query = query.where(exists().where(and_(*place)))
        if self.arrangement:
            query = query.where(JobListing.arrangement.in_(self.arrangement))
        if self.max_years is not None:
            query = query.where(or_(JobListing.min_years.is_(None), JobListing.min_years <= self.max_years))
        for key in self.skill[:8]:
            query = query.where(exists().where(JobSkillRequirement.job_id == JobListing.id, JobSkillRequirement.skill_key == key))
        if self.category:
            query = query.where(exists().where(CompanyCategory.company_id == Company.id, CompanyCategory.category == self.category))
        if self.company:
            query = query.where(Company.slug == self.company)
        return query


_LOAD = (selectinload(JobListing.requirements), selectinload(JobListing.places))
JobFilters = Annotated[Filters, Depends()]
PageNumber = Annotated[int, Query(ge=1, le=200)]


def load_job(db: Db, job_id: str) -> JobListing:
    job = db.scalar(select(JobListing).where(JobListing.id == job_id).options(*_LOAD))
    if job is None:
        raise HTTPException(404, "This job was not found.")
    return job


@router.get("/jobs")
def list_jobs(db: Db, filters: JobFilters, page: PageNumber = 1) -> JobPage:
    """Open jobs, newest first. Public, because source terms do not allow listings behind a sign-up."""
    base = filters.apply(select(JobListing.id).join(Company, Company.id == JobListing.company_id))
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    query = filters.apply(select(JobListing).join(Company, Company.id == JobListing.company_id)).options(*_LOAD)
    rows = db.scalars(query.order_by(JobListing.published_at.desc().nulls_last(), JobListing.id).offset((page - 1) * PAGE).limit(PAGE)).all()
    return JobPage(items=[job_card(j) for j in rows], total=total, page=page, pages=max(1, -(-total // PAGE)))


@router.get("/jobs/status")
def data_status(db: Db) -> dict:
    """How current the job data is, for the banner every job page shows."""
    sources = db.scalars(select(JobSource).where(JobSource.enabled.is_(True))).all()
    active = [s for s in sources if PROVIDERS[s.provider].configured()]
    last = max((s.last_success_at for s in active if s.last_success_at), default=None)
    real = db.scalar(select(func.count()).select_from(JobListing).where(JobListing.is_demo.is_(False), JobListing.expired_at.is_(None))) or 0
    demo = db.scalar(select(func.count()).select_from(JobListing).where(JobListing.is_demo.is_(True), JobListing.expired_at.is_(None))) or 0
    failing = [s for s in active if s.consecutive_failures]
    return {
        "open_jobs": open_job_count(db), "last_success_at": last, "sources": len(active), "failing": len(failing), "waiting": sum(s.last_attempt_at is None for s in active),
        "mode": "live" if real else "demo" if demo else "empty",
        "providers": sorted({PROVIDERS[s.provider].name for s in active}),
        "message": PROVIDER_DOWN if active and len(failing) == len(active) else "",
    }


PROVIDER_DOWN = "Job sources cannot be reached right now. Anything shown was retrieved earlier, and nothing has been filled in to replace it."


def _brief(result: dict) -> MatchBrief:
    required = result["skills"]["required"]
    return MatchBrief(
        score=result["score"], readiness=result["readiness"], readiness_reason=result["readiness_reason"], eligibility=result["eligibility"],
        confidence=result["confidence"], coverage=result["skills"]["coverage"],
        matched=[r["name"] for r in required if r["status"] in ("met", "improve")][:6],
        missing=[r["name"] for r in required if r["status"] in ("missing", "related")][:6],
    )


@router.get("/matches")
def list_matches(
    db: Db, user: CurrentUser, filters: JobFilters, page: PageNumber = 1,
    readiness: Literal["", "reach", "target", "accessible"] = "", everywhere: bool = False,
    sort: Literal["best", "newest"] = "best", all_roles: bool = False,
) -> MatchPage:
    """Jobs ranked for the signed-in person. By default: their country and roles close to their target."""
    ensure_matches(db, user.id)
    preferences = db.get(CandidatePreferences, user.id)
    region_applied = bool(preferences and preferences.country and not everywhere and not filters.country and not filters.city)

    def scope(query: Select, with_readiness: bool = True) -> Select:
        query = filters.apply(query.join(Company, Company.id == JobListing.company_id).join(MatchResult, and_(MatchResult.job_id == JobListing.id, MatchResult.user_id == user.id)))
        if region_applied:
            query = query.where(MatchResult.in_region.is_(True))
        if not all_roles and not filters.role:
            query = query.where(MatchResult.role_fit >= 0.5)
        if readiness and with_readiness:
            query = query.where(MatchResult.readiness == readiness)
        return query

    counts = dict(db.execute(scope(select(MatchResult.readiness, func.count()).select_from(JobListing), with_readiness=False).group_by(MatchResult.readiness)).all())
    counts = {name: counts.get(name, 0) for name in ("reach", "target", "accessible")}
    total = counts[readiness] if readiness else sum(counts.values())
    blocked_last = (MatchResult.eligibility == "blocked").asc()
    order = [JobListing.published_at.desc().nulls_last()] if sort == "newest" else [blocked_last, MatchResult.score.desc(), JobListing.published_at.desc().nulls_last()]
    rows = db.execute(scope(select(JobListing, MatchResult).select_from(JobListing)).options(*_LOAD).order_by(*order, JobListing.id).offset((page - 1) * PAGE).limit(PAGE)).all()
    ids = [job.id for job, _ in rows]
    saved = set(db.scalars(select(SavedJob.job_id).where(SavedJob.user_id == user.id, SavedJob.job_id.in_(ids))))
    applied = dict(db.execute(select(Application.job_id, Application.status).where(Application.user_id == user.id, Application.job_id.in_(ids))).all())
    if page == 1:
        track(db, user.id, "match_search")
        db.commit()
    return MatchPage(
        items=[MatchedJob(job=job_card(job), match=_brief(match.explanation), saved=job.id in saved, application=applied.get(job.id)) for job, match in rows],
        total=total, page=page, pages=max(1, -(-total // PAGE)), counts=counts, region_applied=region_applied,
    )


@router.get("/market")
def read_market(db: Db, user: MaybeUser, role: Annotated[str, Query(max_length=30)], country: Annotated[str, Query(max_length=2)] = "") -> dict:
    """What open listings of a role ask for, with your own level next to each skill when you are signed in."""
    if role not in ROLE_BY_KEY or (country and country not in COUNTRY_NAMES):
        raise HTTPException(422, "Choose values from the lists.")
    report = market(db, role, country)
    skills = load_candidate(db, user.id).skills if user else {}
    for row in report["skills"]:
        row["level"] = skills[row["skill"]].level if row["skill"] in skills else 0
    return report | {"role": role, "role_title": ROLE_BY_KEY[role].title, "country": country, "personal": user is not None}


@router.get("/skill-impact")
def read_skill_impact(db: Db, user: CurrentUser) -> dict:
    """The skills that would bring the most open jobs closer."""
    return skill_impact(db, user.id)


@router.get("/jobs/{job_id}")
def read_job(job_id: str, db: Db, user: MaybeUser) -> JobDetail:
    job = load_job(db, job_id)
    if user:
        track(db, user.id, "job_viewed")
        db.commit()
    return job_detail(job)


@router.get("/jobs/{job_id}/match")
def read_match(job_id: str, db: Db, user: CurrentUser) -> dict:
    """Full explanation of one match, the skill gaps it leaves and the preparation they need."""
    job = load_job(db, job_id)
    result = match_job(db, user.id, job)
    gaps = analyse(db, user.id, job)
    preferences = db.get(CandidatePreferences, user.id)
    weekly = estimator.weekly_hours(preferences.minutes_per_day, preferences.study_days)
    application = db.scalar(select(Application).where(Application.user_id == user.id, Application.job_id == job.id))
    saved = db.get(SavedJob, (user.id, job.id))
    return {
        "match": result, "boosts": boosts(to_engine_job(job), load_candidate(db, user.id), result), "gaps": gaps, "effort": estimator.estimate(gaps, job.seniority, weekly), "saved": saved is not None,
        "is_target": bool(saved and saved.is_target), "application": {"id": application.id, "status": application.status} if application else None,
    }


@router.post("/jobs/{job_id}/verify", dependencies=[limit("verify", 30, 3600)])
def verify_job(job_id: str, db: Db) -> dict:
    """Ask the original source whether this listing is still open."""
    job = load_job(db, job_id)
    if job.is_demo:
        raise HTTPException(400, "This is demonstration data, so there is no source to check.")
    try:
        is_open = verify_listing(db, job)
    except ProviderError as error:
        raise HTTPException(503, f"{error.public} The last successful check still applies.") from error
    if is_open is None:
        return {"checked": False, "message": "This source cannot be checked one listing at a time. It is refreshed on a schedule. Open the original to be sure."}
    return {"checked": True, "open": is_open, "job": job_detail(job), "message": "Still open at the source." if is_open else "This listing has been closed by the employer."}


class CompareBody(BaseModel):
    jobs: list[str]


@router.post("/jobs/compare")
def compare_jobs(body: CompareBody, db: Db, user: CurrentUser) -> dict:
    """Put two to four jobs side by side: shared skills, unique skills, fit and preparation."""
    ids = list(dict.fromkeys(body.jobs))
    if not 2 <= len(ids) <= 4:
        raise HTTPException(400, "Choose between two and four jobs to compare.")
    jobs = [load_job(db, i) for i in ids]
    preferences = db.get(CandidatePreferences, user.id)
    weekly = estimator.weekly_hours(preferences.minutes_per_day, preferences.study_days)
    columns = []
    table: dict[str, dict] = {}
    for job in jobs:
        result = match_job(db, user.id, job)
        effort = estimator.estimate(analyse(db, user.id, job), job.seniority, weekly)
        columns.append({"job": job_card(job), "match": _brief(result), "experience": result["experience"], "effort": {k: effort[k] for k in ("low", "high", "weeks_low", "weeks_high")}, "sponsorship": job.sponsorship})
        levels = {k: i for i in result["skills"]["required"] + result["skills"]["preferred"] for k in i["options"]}
        for r in job.requirements:
            row = table.setdefault(r.skill_key, {"skill": r.skill_key, "name": next(q.name for q in job_detail(job).requirements if q.skill == r.skill_key), "cells": {}})
            row["cells"][job.id] = {"kind": r.kind, "alternative": r.any_of_group is not None, "status": levels.get(r.skill_key, {}).get("status")}
    rows = sorted(table.values(), key=lambda r: (-sum(c["kind"] == "required" for c in r["cells"].values()), -len(r["cells"]), r["name"]))
    for row in rows:
        kinds = [c["kind"] for c in row["cells"].values()]
        row["group"] = "common" if len(kinds) == len(jobs) else "shared" if len(kinds) > 1 else "specific" if "required" in kinds else "optional"
    return {"columns": columns, "skills": rows, "roles": [ROLE_BY_KEY[j.role_key].title for j in jobs]}
