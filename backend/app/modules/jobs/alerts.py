"""Checks saved alerts against newly retrieved listings and creates in-app notifications."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.data.places import covers
from app.db.base import utcnow
from app.db.models import JobAlert, JobListing, MatchResult, Notification
from app.modules.jobs.ingest import still_open
from app.modules.matching.service import ensure_matches

logger = logging.getLogger(__name__)
MAX_PER_ALERT = 10


def matches_filters(job: JobListing, filters: dict) -> bool:
    if filters.get("roles") and job.role_key not in filters["roles"]:
        return False
    if filters.get("companies") and job.company.slug not in filters["companies"]:
        return False
    if filters.get("skills") and not set(filters["skills"]) <= {r.skill_key for r in job.requirements}:
        return False
    if filters.get("country") and not any(covers(p.country, filters["country"]) for p in job.places):
        return False
    if filters.get("arrangements") and job.arrangement not in filters["arrangements"]:
        return False
    max_years = filters.get("max_years")
    return max_years is None or job.min_years is None or job.min_years <= max_years


def notify(db: Session, user_id: str, kind: str, title: str, body: str, link: str, dedupe_key: str) -> bool:
    exists = db.scalar(select(Notification.id).where(Notification.user_id == user_id, Notification.dedupe_key == dedupe_key))
    if exists:
        return False
    db.add(Notification(user_id=user_id, kind=kind, title=title[:200], body=body[:400], link=link, dedupe_key=dedupe_key))
    db.flush()
    return True


def run_alerts(db: Session) -> int:
    """Only listings first seen since the last check, still open, not duplicates and not demonstration data."""
    sent = 0
    for alert_id in db.scalars(select(JobAlert.id).where(JobAlert.enabled.is_(True))).all():
        try:
            sent += _run_alert(db, alert_id)
        except Exception:  # one broken alert must not silence everybody else's
            db.rollback()
            logger.exception("alert failed", extra={"alert": alert_id})
    return sent


def _run_alert(db: Session, alert_id: str) -> int:
    alert = db.get(JobAlert, alert_id)
    if alert is None:
        return 0
    now = utcnow()
    jobs = db.scalars(
        select(JobListing)
        .where(JobListing.first_seen_at > alert.checked_at, still_open(), JobListing.is_demo.is_(False))
        .options(selectinload(JobListing.requirements), selectinload(JobListing.places))
    ).all()
    if jobs:
        ensure_matches(db, alert.user_id)
    fitting = []
    for job in jobs:
        result = db.get(MatchResult, (alert.user_id, job.id))
        if result is not None and result.score >= alert.min_score and matches_filters(job, alert.filters):
            fitting.append((result.score, job))
    fitting.sort(key=lambda pair: (-pair[0], pair[1].title))
    count = 0
    for score, job in fitting[:MAX_PER_ALERT]:
        count += notify(db, alert.user_id, "job", f"{job.title} at {job.company.name}", f"New listing for your alert '{alert.name}'. Compatibility {score}.", f"/jobs/{job.id}", f"job:{job.id}")
    if (more := len(fitting) - MAX_PER_ALERT) > 0:
        count += notify(db, alert.user_id, "job", f"{more} more new jobs fit '{alert.name}'", "The best ones are listed separately. See the rest in Career Match.", "/match", f"more:{alert.id}:{now.isoformat()}")
    alert.checked_at = now
    db.commit()
    return count
