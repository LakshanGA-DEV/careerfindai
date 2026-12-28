"""What would change if you learned one more skill. Uses the normal matching rules, so every number can be checked."""

from collections import Counter
from dataclasses import replace

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.data.skills import IMPLIED, LEVELS, SKILL_BY_KEY
from app.db.models import JobListing, MatchResult
from app.modules.jobs.ingest import still_open
from app.modules.learning.estimator import skill_hours
from app.modules.matching.engine import NEEDED_LEVEL, Candidate, Job, SkillState, match
from app.modules.matching.service import ensure_matches, load_candidate, to_engine_job

_ORDER = {"reach": 0, "target": 1, "accessible": 2}
MIN_LOCAL_JOBS = 5


def with_skill(candidate: Candidate, key: str, level: int) -> Candidate:
    """The same person after learning a skill to this level and confirming it with a check."""
    skills = dict(candidate.skills)
    current = skills.get(key)
    skills[key] = SkillState(max(level, current.level if current else 0), level, level, True)
    for child in IMPLIED.get(key, ()):
        if child not in skills or skills[child].level < level - 1:
            skills[child] = SkillState(max(1, level - 1), 0, None, True, inferred_from=key)
    return replace(candidate, skills=skills)


def boosts(job: Job, candidate: Candidate, current: dict, limit: int = 5) -> dict:
    """How the score of one job would rise, skill by skill and with the best three together."""
    weights = get_settings().weights
    level = NEEDED_LEVEL.get(job.seniority, 2)
    rows = []
    for required, items in ((True, current["skills"]["required"]), (False, current["skills"]["preferred"])):
        for item in items:
            if item["verified"] and item["status"] == "met":
                continue
            key = item["skill"]
            after = match(job, with_skill(candidate, key, level), weights)
            gain = after["score"] - current["score"]
            if gain > 0:
                state = candidate.skills.get(key)
                low, high = skill_hours(key, min(state.level if state else 0, level), level)
                rows.append({
                    "skill": key, "name": SKILL_BY_KEY[key].name, "required": required, "known": bool(state and state.level >= level), "level": LEVELS[level],
                    "score": after["score"], "gain": gain, "readiness": after["readiness"], "hours_low": round(low), "hours_high": round(high),
                })
    rows.sort(key=lambda r: (-r["gain"], r["hours_low"], r["name"]))
    together = None
    if len(rows) > 1:
        person = candidate
        for row in rows[:3]:
            person = with_skill(person, row["skill"], level)
        after = match(job, person, weights)
        together = {"skills": [r["name"] for r in rows[:3]], "score": after["score"], "readiness": after["readiness"]}
    return {"skills": rows[:limit], "together": together}


def skill_impact(db: Session, user_id: str, limit: int = 8) -> dict:
    """Which single skill brings the most open jobs closer."""
    ensure_matches(db, user_id)
    candidate = load_candidate(db, user_id)
    weights = get_settings().weights
    query = (
        select(JobListing, MatchResult)
        .join(MatchResult, MatchResult.job_id == JobListing.id)
        .where(MatchResult.user_id == user_id, MatchResult.role_fit >= 0.5, MatchResult.eligibility != "blocked", still_open())
        .options(selectinload(JobListing.requirements), selectinload(JobListing.places))
    )
    rows = db.execute(query.where(MatchResult.in_region.is_(True)).order_by(JobListing.id)).all()
    local = len(rows) >= MIN_LOCAL_JOBS
    if not local:
        rows = db.execute(query.order_by(JobListing.id)).all()
    jobs = [(to_engine_job(job), job, result.explanation) for job, result in rows]
    open_items: Counter[str] = Counter()
    for _, _, explanation in jobs:
        for item in explanation["skills"]["required"]:
            if item["status"] != "met":
                open_items[item["skill"]] += 1
    found = []
    for key in open_items:
        moved, gains, examples = 0, [], []
        for engine_job, job, before in jobs:
            if not any(r.skill == key for r in engine_job.requirements):
                continue
            after = match(engine_job, with_skill(candidate, key, NEEDED_LEVEL.get(engine_job.seniority, 2)), weights)
            gains.append(after["score"] - before["score"])
            if _ORDER[after["readiness"]] > _ORDER[before["readiness"]]:
                moved += 1
                examples.append({"id": job.id, "title": job.title, "company": job.company.name, "score": before["score"], "after": after["score"], "readiness": after["readiness"]})
        state = candidate.skills.get(key)
        low, high = skill_hours(key, min(state.level if state else 0, 2), 2)
        examples.sort(key=lambda e: (-_ORDER[e["readiness"]], -e["after"]))
        found.append({
            "skill": key, "name": SKILL_BY_KEY[key].name, "jobs": len(gains), "moved": moved, "average_gain": round(sum(gains) / len(gains), 1),
            "hours_low": round(low), "hours_high": round(high), "examples": examples[:3],
        })
    found.sort(key=lambda r: (-r["moved"], -r["average_gain"] * r["jobs"], r["hours_low"], r["name"]))
    useful = [r for r in found if r["moved"]] or [r for r in found if r["average_gain"] >= 1]
    return {"considered": len(jobs), "local": local, "skills": useful[:limit]}
