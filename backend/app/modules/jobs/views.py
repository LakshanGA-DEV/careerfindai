"""Response shapes for jobs and companies, shared by several routes."""

from datetime import datetime

from pydantic import BaseModel

from app.data.companies import CATEGORIES
from app.data.places import place_label
from app.data.roles import ROLE_BY_KEY
from app.data.skills import SKILL_BY_KEY
from app.db.models import Company, JobListing
from app.integrations.job_sources.adapters import PROVIDERS
from app.modules.jobs.ingest import freshness


class CompanyBrief(BaseModel):
    slug: str
    name: str
    categories: list[str]


class Salary(BaseModel):
    low: float
    high: float
    currency: str
    period: str
    kind: str


class SourceInfo(BaseModel):
    provider: str
    kind: str
    attribution: str
    url: str
    first_seen_at: datetime
    retrieved_at: datetime
    verified_at: datetime


class JobCard(BaseModel):
    id: str
    title: str
    role: str
    role_title: str
    seniority: str
    company: CompanyBrief
    location: str
    places: list[str]
    arrangement: str
    employment_type: str
    min_years: float | None
    max_years: float | None
    salary: Salary | None
    published_at: datetime | None
    freshness: str
    source: SourceInfo
    skills: list[str]


class Requirement(BaseModel):
    skill: str
    name: str
    kind: str
    group: int | None
    evidence: str


class JobDetail(JobCard):
    description: str
    description_is_partial: bool
    apply_url: str
    deadline_at: datetime | None
    expired_at: datetime | None
    sponsorship: str | None
    authorisation_note: str
    requirements: list[Requirement]


def company_brief(company: Company) -> CompanyBrief:
    return CompanyBrief(slug=company.slug, name=company.name, categories=[CATEGORIES[c.category] for c in company.categories])


def _card_fields(job: JobListing) -> dict:
    provider = PROVIDERS[job.source.provider]
    salary = None
    if job.salary_min and job.salary_max and job.salary_currency and job.salary_period:
        salary = Salary(low=job.salary_min, high=job.salary_max, currency=job.salary_currency, period=job.salary_period, kind=job.salary_kind)
    return dict(
        id=job.id, title=job.title, role=job.role_key, role_title=ROLE_BY_KEY[job.role_key].title, seniority=job.seniority,
        company=company_brief(job.company), location=job.location_text, places=[p for p in (place_label(p.country, p.city) for p in job.places) if p],
        arrangement=job.arrangement, employment_type=job.employment_type, min_years=job.min_years, max_years=job.max_years, salary=salary,
        published_at=job.published_at, freshness=freshness(job),
        source=SourceInfo(
            provider=provider.name, kind=provider.kind, attribution=provider.attribution, url=job.source_url, first_seen_at=job.first_seen_at,
            retrieved_at=job.retrieved_at, verified_at=job.verified_at,
        ),
        skills=[SKILL_BY_KEY[r.skill_key].name for r in job.requirements if r.kind == "required"][:8],
    )


def job_card(job: JobListing) -> JobCard:
    return JobCard(**_card_fields(job))


def job_detail(job: JobListing) -> JobDetail:
    return JobDetail(
        **_card_fields(job), description=job.description, description_is_partial=job.description_is_partial, apply_url=job.apply_url,
        deadline_at=job.deadline_at, expired_at=job.expired_at, sponsorship=job.sponsorship, authorisation_note=job.authorisation_note,
        requirements=[
            Requirement(skill=r.skill_key, name=SKILL_BY_KEY[r.skill_key].name, kind=r.kind, group=r.any_of_group, evidence=r.evidence) for r in job.requirements
        ],
    )
