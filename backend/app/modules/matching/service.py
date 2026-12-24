"""Loads candidates and jobs for the matching engine and stores the results."""

import threading

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.db.models import (
    CandidatePreferences,
    CandidateProfile,
    CandidateSkill,
    Experience,
    JobListing,
    MatchResult,
    Project,
    TargetRole,
)
from app.modules.jobs.ingest import jobs_revision
from app.modules.matching.engine import Candidate, Job, JobRequirement, effective_skills, match


def touch_profile(db: Session, user_id: str) -> None:
    """Mark stored matches as outdated after any change to what the engine reads."""
    profile = db.get(CandidateProfile, user_id)
    if profile:
        profile.revision += 1


def load_candidate(db: Session, user_id: str) -> Candidate:
    profile = db.get(CandidateProfile, user_id) or CandidateProfile(user_id=user_id, experience_category="fresher", years_total=0, years_relevant=0)
    preferences = db.get(CandidatePreferences, user_id)
    roles = db.scalars(select(TargetRole).where(TargetRole.user_id == user_id).order_by(TargetRole.is_primary.desc(), TargetRole.id)).all()
    skills = db.scalars(select(CandidateSkill).where(CandidateSkill.user_id == user_id).options(selectinload(CandidateSkill.evidence))).all()
    projects = db.scalars(select(Project).where(Project.user_id == user_id)).all()
    shown = {key for project in projects for key in project.skills}
    other: dict[str, float] = {}
    for item in db.scalars(select(Experience).where(Experience.user_id == user_id)):
        if item.kind != "professional" and item.relevant:
            other[item.kind] = other.get(item.kind, 0) + item.months
    rows = {s.skill_key: (s.claimed_level, s.assessed_level, bool(s.evidence) or s.skill_key in shown) for s in skills}
    return Candidate(
        roles=[r.role_key for r in roles],
        category=profile.experience_category,
        skills=effective_skills(rows),
        years_professional_relevant=profile.years_relevant,
        years_professional_total=profile.years_total,
        other_months=other,
        country=preferences.country if preferences else "",
        work_countries=list(preferences.work_countries) if preferences else [],
        cities=list(preferences.cities) if preferences else [],
        arrangements=list(preferences.arrangements) if preferences else [],
        salary_min=preferences.salary_min if preferences else None,
        salary_currency=preferences.salary_currency if preferences else "",
    )


def to_engine_job(job: JobListing) -> Job:
    return Job(
        role=job.role_key,
        seniority=job.seniority,
        requirements=[JobRequirement(r.skill_key, r.kind == "required", r.any_of_group) for r in job.requirements],
        min_years=job.min_years,
        max_years=job.max_years,
        places=[(p.country, p.city) for p in job.places],
        arrangement=job.arrangement,
        sponsorship=job.sponsorship,
        salary_max=job.salary_max,
        salary_currency=job.salary_currency,
        salary_period=job.salary_period,
        partial=job.description_is_partial,
    )


def match_job(db: Session, user_id: str, job: JobListing) -> dict:
    return match(to_engine_job(job), load_candidate(db, user_id), get_settings().weights)


_refresh_lock = threading.Lock()


def ensure_matches(db: Session, user_id: str) -> None:
    """Recompute all matches when the profile or the set of jobs has changed since the last run."""
    with _refresh_lock:
        _refresh_matches(db, user_id)


def _refresh_matches(db: Session, user_id: str) -> None:
    # The row lock serialises refreshes for one person across processes on PostgreSQL.
    profile = db.scalar(
        select(CandidateProfile)
        .where(CandidateProfile.user_id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if profile is None:
        return
    current = jobs_revision(db)
    if profile.matched_revision == profile.revision and profile.matched_jobs_revision == current:
        return
    candidate = load_candidate(db, user_id)
    weights = get_settings().weights
    jobs = db.scalars(
        select(JobListing)
        .where(JobListing.expired_at.is_(None), JobListing.duplicate_of_id.is_(None))
        .options(selectinload(JobListing.requirements), selectinload(JobListing.places))
    ).all()
    db.execute(delete(MatchResult).where(MatchResult.user_id == user_id))
    for job in jobs:
        result = match(to_engine_job(job), candidate, weights)
        db.add(
            MatchResult(
                user_id=user_id,
                job_id=job.id,
                score=result["score"],
                readiness=result["readiness"],
                eligibility=result["eligibility"],
                in_region=result["in_region"],
                role_fit=result["role_fit"],
                explanation=result,
            )
        )
    profile.matched_revision = profile.revision
    profile.matched_jobs_revision = current
    db.commit()
