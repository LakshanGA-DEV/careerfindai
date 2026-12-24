"""Synchronises configured sources into the database: normalise, deduplicate, expire."""

import hashlib
import logging
import re
from datetime import datetime, timedelta

from sqlalchemy import ColumnElement, and_, func, or_, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.data.roles import classify_role
from app.db.base import utcnow
from app.db.models import (
    Company,
    JobListing,
    JobPlace,
    JobSkillRequirement,
    JobSource,
    JobSyncRun,
    SystemState,
)
from app.integrations.job_sources.adapters import PROVIDERS
from app.integrations.job_sources.base import (
    FetchResult,
    HttpClient,
    ProviderError,
    ProviderMalformed,
    RawJob,
)
from app.modules.jobs.extract import extract_facts, extract_pay, extract_seniority
from app.modules.jobs.places import parse_places

logger = logging.getLogger(__name__)

LOCK_MINUTES = 15
AGGREGATOR_EXPIRY_DAYS = 7
_KIND_ORDER = {"official": 0, "aggregator": 1, "demo": 2}


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:80] or "company"


def normalise_company(name: str) -> str:
    cleaned = re.sub(r"\b(private|pvt|limited|ltd|inc|llc|gmbh|corp|corporation|software|technologies|plc)\b\.?", "", name.lower())
    return re.sub(r"[^a-z0-9]+", "", cleaned)


# Raise this when the rules that read skills, years or places improve, so stored listings are read again.
READER_VERSION = "2"
SUDDENLY_EMPTY_FROM = 10  # open listings
SUDDENLY_EMPTY_TRIES = 3


def _digest(*parts: str) -> str:
    return hashlib.sha256("\x1f".join(parts).encode()).hexdigest()


def bump_jobs_revision(db: Session) -> None:
    state = db.get(SystemState, "jobs_revision")
    if state is None:
        db.add(SystemState(key="jobs_revision", value=1))
    else:
        state.value += 1


def jobs_revision(db: Session) -> int:
    return db.scalar(select(SystemState.value).where(SystemState.key == "jobs_revision")) or 0


def claim_source(db: Session, source_id: int) -> bool:
    """Take a short lease so two workers never synchronise the same source at once."""
    now = utcnow()
    claimed = db.execute(
        update(JobSource)
        .where(JobSource.id == source_id, or_(JobSource.locked_until.is_(None), JobSource.locked_until < now))
        .values(locked_until=now + timedelta(minutes=LOCK_MINUTES), last_attempt_at=now)
    )
    db.commit()
    return claimed.rowcount == 1


def sync_source(db: Session, source: JobSource, http: HttpClient | None = None) -> JobSyncRun | None:
    """Run one synchronisation. Returns None when another worker holds the lease."""
    if not claim_source(db, source.id):
        return None
    run = JobSyncRun(source_id=source.id)
    db.add(run)
    db.commit()
    client = http or HttpClient()
    try:
        provider = PROVIDERS[source.provider](client)
        result = provider.fetch(source.board, lambda title: classify_role(title) is not None)
        _reject_sudden_emptiness(db, source, result)
        _apply(db, source, run, result)
        source.last_success_at = utcnow()
        source.last_error = ""
        source.consecutive_failures = 0
        run.status = "succeeded"
        run.error = " ".join(result.notes)[:400]
    except Exception as error:  # a broken feed must never take the worker down
        db.rollback()
        db.refresh(run)
        db.refresh(source)
        known = isinstance(error, ProviderError)
        message = f"{error.public} ({error})" if known else f"Unexpected {type(error).__name__}"
        if not known:
            logger.exception("sync failed", extra={"provider": source.provider, "board": source.board})
        source.last_error = message[:400]
        source.consecutive_failures += 1
        run.status = "failed"
        run.error = message[:400]
    finally:
        if http is None:
            client.close()
    source.locked_until = None
    run.finished_at = utcnow()
    db.commit()
    logger.info(
        "sync finished",
        extra={"provider": source.provider, "board": source.board, "status": run.status, "jobs_read": run.fetched, "jobs_new": run.created},
    )
    return run


def _reject_sudden_emptiness(db: Session, source: JobSource, result: FetchResult) -> None:
    """A provider that answers with nothing is more often broken than out of jobs. Believe it only when it repeats."""
    if result.fetched or not result.complete or source.consecutive_failures >= SUDDENLY_EMPTY_TRIES:
        return
    listed = db.scalar(select(func.count()).select_from(JobListing).where(JobListing.source_id == source.id, JobListing.expired_at.is_(None))) or 0
    if listed >= SUDDENLY_EMPTY_FROM:
        raise ProviderMalformed(f"an empty list, although {listed} jobs were open")


def _apply(db: Session, source: JobSource, run: JobSyncRun, result: FetchResult) -> None:
    now = utcnow()
    is_demo = source.provider == "demo" or bool(get_settings().provider_replay_url)
    existing = {j.external_id: j for j in db.scalars(select(JobListing).where(JobListing.source_id == source.id))}
    seen: set[str] = set()
    touched: set[str] = set()
    companies: dict[str, Company] = {}
    run.fetched = result.fetched
    run.out_of_scope = result.skipped
    for raw in result.jobs:
        if not raw.source_url or raw.external_id in seen:
            continue  # a listing that cannot be traced back to its source is not shown
        seen.add(raw.external_id)
        digest = _digest(READER_VERSION, *(str(value) for value in vars(raw).values()))
        job = existing.get(raw.external_id)
        if job is not None and job.content_hash == digest:
            if job.expired_at is not None:
                job.expired_at = None
                touched.add(job.fingerprint)
            job.verified_at = now
            run.unchanged += 1
            continue
        company = source.company or _company_for(db, raw.company_name, companies, is_demo)
        if job is None:
            job = JobListing(source=source, external_id=raw.external_id, first_seen_at=now)
            run.created += 1
        else:
            touched.add(job.fingerprint)
            run.updated += 1
            job.requirements, job.places = [], []
            db.flush()  # remove the old rows first: a skill may appear only once per job
        _fill(job, raw, company, digest, now, is_demo)
        db.add(job)
        touched.add(job.fingerprint)
    if result.complete:
        gone = [j for key, j in existing.items() if key not in seen and j.expired_at is None]
    else:
        cutoff = now - timedelta(days=AGGREGATOR_EXPIRY_DAYS)
        gone = [j for key, j in existing.items() if key not in seen and j.expired_at is None and j.verified_at < cutoff]
    for job in gone:
        job.expired_at = now
        touched.add(job.fingerprint)
    run.expired = len(gone)
    db.flush()
    run.duplicates = resolve_duplicates(db, touched)
    if run.created or run.updated or run.expired or touched:
        bump_jobs_revision(db)
    db.commit()


def _company_for(db: Session, name: str, cache: dict[str, Company], is_demo: bool) -> Company:
    key = normalise_company(name) or "unknown"
    if key in cache:
        return cache[key]
    slug = slugify(name or "Unnamed employer")
    company = db.scalar(select(Company).where(Company.slug == slug))
    if company is None:
        company = next((c for c in db.scalars(select(Company)) if normalise_company(c.name) == key), None)
    if company is None:
        company = Company(slug=slug, name=name or "Unnamed employer", origin="provider", is_demo=is_demo)
        db.add(company)
        db.flush()
    cache[key] = company
    return company


def _fill(job: JobListing, raw: RawJob, company: Company, digest: str, now: datetime, is_demo: bool) -> None:
    facts = extract_facts(raw.description, raw.title)
    places = parse_places(raw.location_text, raw.country_hint)
    job.company = company
    job.title = raw.title[:300]
    job.role_key = classify_role(raw.title) or "software-engineer"
    job.seniority = extract_seniority(raw.title, facts.min_years)
    job.location_text = raw.location_text[:300]
    job.arrangement = raw.arrangement
    job.employment_type = raw.employment_type[:40]
    job.description = raw.description
    job.description_is_partial = raw.description_is_partial
    job.min_years, job.max_years = facts.min_years, facts.max_years
    job.sponsorship, job.authorisation_note = facts.sponsorship, facts.authorisation_note
    job.salary_min, job.salary_max = raw.salary_min, raw.salary_max
    job.salary_currency, job.salary_period, job.salary_kind = raw.salary_currency, raw.salary_period, raw.salary_kind
    if raw.salary_min is None and (pay := extract_pay(raw.description)):
        job.salary_min, job.salary_max = pay.low, pay.high
        job.salary_currency, job.salary_period, job.salary_kind = pay.currency, pay.period, pay.kind
    job.apply_url, job.source_url = raw.apply_url or raw.source_url, raw.source_url
    job.published_at, job.deadline_at = raw.published_at, raw.deadline_at
    job.retrieved_at = job.verified_at = now
    job.expired_at = None
    job.content_hash = digest
    job.is_demo = is_demo
    where = ",".join(sorted(f"{c}:{city}" for c, city in places)) or raw.location_text.lower()
    job.fingerprint = _digest(normalise_company(company.name), re.sub(r"\W+", " ", raw.title.lower()).strip(), where)
    job.places = [JobPlace(country=c, city=city) for c, city in places]
    job.requirements = [
        JobSkillRequirement(skill_key=r.skill_key, kind=r.kind, any_of_group=r.any_of_group, evidence=r.evidence)
        for r in facts.requirements
    ]


def resolve_duplicates(db: Session, fingerprints: set[str]) -> int:
    """Point repeated listings at one canonical listing, preferring the employer's own board."""
    if not fingerprints:
        return 0
    groups: dict[str, list[JobListing]] = {}
    ordered = sorted(fingerprints)
    for start in range(0, len(ordered), 400):
        rows = db.scalars(select(JobListing).where(JobListing.fingerprint.in_(ordered[start : start + 400])))
        for job in rows:
            groups.setdefault(job.fingerprint, []).append(job)
    hidden = 0
    for jobs in groups.values():
        open_jobs = sorted(
            (j for j in jobs if j.expired_at is None),
            key=lambda j: (_KIND_ORDER[PROVIDERS[j.source.provider].kind], j.first_seen_at, j.external_id),
        )
        for job in jobs:
            job.duplicate_of_id = None
        for job in open_jobs[1:]:
            job.duplicate_of_id = open_jobs[0].id
            hidden += 1
    return hidden


def verify_listing(db: Session, job: JobListing, http: HttpClient | None = None) -> bool | None:
    """Ask the provider about one listing right now and record the answer."""
    client = http or HttpClient()
    try:
        is_open = PROVIDERS[job.source.provider](client).is_open(job.source.board, job.external_id)
    finally:
        if http is None:
            client.close()
    if is_open is None:
        return None
    now = utcnow()
    if is_open:
        reopened = job.expired_at is not None
        job.verified_at, job.expired_at = now, None
        changed = reopened
    else:
        changed = job.expired_at is None
        job.expired_at = job.expired_at or now
    db.flush()
    if changed:
        resolve_duplicates(db, {job.fingerprint})
        bump_jobs_revision(db)
    db.commit()
    return is_open


def due_sources(db: Session) -> list[JobSource]:
    """Enabled sources whose interval has passed. Failing sources back off up to a day."""
    now = utcnow()
    due = []
    for source in db.scalars(select(JobSource).where(JobSource.enabled.is_(True)).order_by(JobSource.id)):
        if not PROVIDERS[source.provider].configured():
            continue
        if source.last_attempt_at is None:
            due.append(source)
            continue
        hours = float(source.interval_hours)
        if source.consecutive_failures:
            hours = min(24.0, 0.25 * 4 ** (source.consecutive_failures - 1))
        if source.last_attempt_at + timedelta(hours=hours) <= now:
            due.append(source)
    return due


def freshness(job: JobListing, now: datetime | None = None) -> str:
    """demo, expired, live (checked recently) or cached (not checked lately)."""
    now = now or utcnow()
    if job.is_demo:
        return "demo"
    if job.expired_at is not None or (job.deadline_at is not None and job.deadline_at < now):
        return "expired"
    window = timedelta(hours=get_settings().live_window_hours)
    return "live" if now - job.verified_at <= window else "cached"


def still_open() -> ColumnElement[bool]:
    """Listed by its source, not a repeat, and not past its closing date."""
    return and_(JobListing.expired_at.is_(None), JobListing.duplicate_of_id.is_(None), or_(JobListing.deadline_at.is_(None), JobListing.deadline_at >= utcnow()))


def open_job_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(JobListing).where(still_open())) or 0
