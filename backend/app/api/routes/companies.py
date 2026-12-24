from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, Db, MaybeUser
from app.data.companies import CATEGORIES, GENERIC_STAGES
from app.data.roles import ROLE_BY_KEY
from app.data.skills import SKILL_BY_KEY
from app.db.models import Company, CompanyCategory, JobListing, JobSource, MatchResult, SavedCompany
from app.integrations.job_sources.adapters import PROVIDERS
from app.modules.jobs.views import job_card
from app.modules.matching.service import ensure_matches

router = APIRouter(prefix="/companies", tags=["companies"])
_OPEN = (JobListing.expired_at.is_(None), JobListing.duplicate_of_id.is_(None))


def _open_counts(db: Db, ids: list[int]) -> dict[int, int]:
    return dict(db.execute(select(JobListing.company_id, func.count()).where(JobListing.company_id.in_(ids), *_OPEN).group_by(JobListing.company_id)).all())


def _readiness(db: Db, user_id: str, ids: list[int]) -> dict[int, dict]:
    """Best matching open job per company. Employer type plays no part in this."""
    ensure_matches(db, user_id)
    rows = db.execute(
        select(JobListing.company_id, MatchResult.score, MatchResult.readiness)
        .join(MatchResult, MatchResult.job_id == JobListing.id)
        .where(MatchResult.user_id == user_id, JobListing.company_id.in_(ids), MatchResult.role_fit >= 0.5, *_OPEN)
        .order_by(MatchResult.score.desc())
    )
    best: dict[int, dict] = {}
    for company_id, score, readiness in rows:
        best.setdefault(company_id, {"score": score, "readiness": readiness})
    return best


def _company_out(company: Company, open_jobs: int, fit: dict | None, has_feed: bool, saved: bool) -> dict:
    return {
        "slug": company.slug, "name": company.name, "industry": company.industry, "description": company.description, "headquarters": company.headquarters,
        "categories": [{"key": c.category, "name": CATEGORIES[c.category]} for c in company.categories], "website": company.website, "careers_url": company.careers_url,
        "tech_areas": company.tech_areas, "roles": [{"key": r, "title": ROLE_BY_KEY[r].title} for r in company.typical_roles if r in ROLE_BY_KEY],
        "open_jobs": open_jobs, "has_feed": has_feed, "fit": fit, "saved": saved, "origin": company.origin, "is_demo": company.is_demo,
        "source_url": company.source_url, "verified_at": company.verified_at,
    }


@router.get("")
def list_companies(
    db: Db, user: MaybeUser, q: Annotated[str, Query(max_length=80)] = "", category: str = "", role: str = "", hiring: bool = False, saved: bool = False,
) -> list[dict]:
    """The company directory. Companies stay listed when they have no open jobs here."""
    query = select(Company).order_by(Company.name)
    if q:
        pattern = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.where(or_(Company.name.ilike(pattern, escape="\\"), Company.industry.ilike(pattern, escape="\\")))
    if category:
        query = query.where(exists().where(CompanyCategory.company_id == Company.id, CompanyCategory.category == category))
    if hiring:
        query = query.where(exists().where(JobListing.company_id == Company.id, *_OPEN))
    companies = db.scalars(query.limit(300)).all()
    if role:
        hiring_for = set(db.scalars(select(JobListing.company_id).where(JobListing.role_key == role, *_OPEN).distinct()))
        companies = [c for c in companies if role in c.typical_roles or c.id in hiring_for]
    ids = [c.id for c in companies]
    counts = _open_counts(db, ids)
    fits = _readiness(db, user.id, ids) if user else {}
    feeds = set(db.scalars(select(JobSource.company_id).where(JobSource.enabled.is_(True), JobSource.company_id.is_not(None))))
    mine = set(db.scalars(select(SavedCompany.company_id).where(SavedCompany.user_id == user.id))) if user else set()
    rows = [_company_out(c, counts.get(c.id, 0), fits.get(c.id), c.id in feeds, c.id in mine) for c in companies if not saved or c.id in mine]
    return sorted(rows, key=lambda r: (-(r["fit"] or {"score": -1})["score"], r["open_jobs"] == 0, r["name"].lower()))


def _find(db: Db, slug: str) -> Company:
    company = db.scalar(select(Company).where(Company.slug == slug).options(selectinload(Company.research)))
    if company is None:
        raise HTTPException(404, "This company is not in the directory.")
    return company


@router.get("/{slug}")
def read_company(slug: str, db: Db, user: MaybeUser) -> dict:
    company = _find(db, slug)
    jobs = db.scalars(
        select(JobListing).where(JobListing.company_id == company.id, *_OPEN).options(selectinload(JobListing.requirements), selectinload(JobListing.places))
        .order_by(JobListing.published_at.desc().nulls_last())
    ).all()
    source = db.scalar(select(JobSource).where(JobSource.company_id == company.id))
    fits = _readiness(db, user.id, [company.id]) if user else {}
    saved = bool(user and db.get(SavedCompany, (user.id, company.id)))
    matches = {m.job_id: m for m in db.scalars(select(MatchResult).where(MatchResult.user_id == user.id, MatchResult.job_id.in_([j.id for j in jobs])))} if user else {}
    jobs = sorted(jobs, key=lambda j: -(matches[j.id].score if j.id in matches else 0))
    return _company_out(company, len(jobs), fits.get(company.id), source is not None, saved) | {
        "jobs": [{"job": job_card(j), "score": matches[j.id].score if j.id in matches else None, "readiness": matches[j.id].readiness if j.id in matches else None} for j in jobs[:60]],
        "technology": technology_demand(jobs),
        "hiring_process": {
            "verified": [
                {"stage": r.stage, "title": r.title, "summary": r.summary, "applies_to": r.applies_to, "source_url": r.source_url, "verified_at": r.verified_at}
                for r in company.research
            ],
            "common_practice": [] if company.research else GENERIC_STAGES,
        },
        "source": {"provider": PROVIDERS[source.provider].name, "last_success_at": source.last_success_at, "last_error": bool(source.consecutive_failures)} if source else None,
    }


def technology_demand(jobs: list[JobListing]) -> list[dict]:
    """How often each skill appears in the company's current listings, required and preferred kept apart."""
    counts: dict[str, dict] = {}
    for job in jobs:
        for r in job.requirements:
            row = counts.setdefault(r.skill_key, {"skill": r.skill_key, "name": SKILL_BY_KEY[r.skill_key].name, "required": 0, "preferred": 0})
            row[r.kind] += 1
    return sorted(counts.values(), key=lambda r: (-r["required"], -r["preferred"], r["name"]))[:20]


@router.put("/{slug}/saved", status_code=204)
def save_company(slug: str, db: Db, user: CurrentUser) -> None:
    company = _find(db, slug)
    if db.get(SavedCompany, (user.id, company.id)) is None:
        db.add(SavedCompany(user_id=user.id, company_id=company.id))
        db.commit()


@router.delete("/{slug}/saved", status_code=204)
def unsave_company(slug: str, db: Db, user: CurrentUser) -> None:
    row = db.get(SavedCompany, (user.id, _find(db, slug).id))
    if row:
        db.delete(row)
        db.commit()
