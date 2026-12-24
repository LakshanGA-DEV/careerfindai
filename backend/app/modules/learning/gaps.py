"""Compares a candidate with the jobs they care about and ranks what to learn next."""

from collections import defaultdict
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.data.roles import ROLE_BY_KEY
from app.data.skills import IMPLIED, LEVELS, RELATED_GROUPS, SKILL_BY_KEY
from app.db.models import CandidateSkill, JobListing, MatchResult, Project, SavedJob
from app.modules.matching.engine import NEEDED_LEVEL, Candidate, SkillState
from app.modules.matching.service import ensure_matches, load_candidate

SHORTLIST_SIZE = 12
PREFERRED_WEIGHT = 0.35
BASELINE_WEIGHT = 0.5


@dataclass
class Demand:
    skill: str
    needed: int = 1
    required_in: list[JobListing] = field(default_factory=list)
    preferred_in: list[JobListing] = field(default_factory=list)
    alternatives: set[str] = field(default_factory=set)
    from_baseline: bool = False


def target_jobs(db: Session, user_id: str) -> tuple[list[JobListing], str]:
    """Jobs the analysis is based on: the person's selected jobs, or their closest matches."""
    options = (selectinload(JobListing.requirements), selectinload(JobListing.places))
    selected = db.scalars(
        select(JobListing)
        .join(SavedJob, SavedJob.job_id == JobListing.id)
        .where(SavedJob.user_id == user_id, SavedJob.is_target.is_(True), JobListing.expired_at.is_(None))
        .options(*options)
    ).all()
    if selected:
        return list(selected), "selected"
    ensure_matches(db, user_id)
    base = (
        select(JobListing)
        .join(MatchResult, MatchResult.job_id == JobListing.id)
        .where(MatchResult.user_id == user_id, MatchResult.role_fit >= 1.0, MatchResult.eligibility != "blocked", JobListing.expired_at.is_(None))
        .order_by(MatchResult.in_region.desc(), MatchResult.score.desc())
        .limit(SHORTLIST_SIZE)
        .options(*options)
    )
    return list(db.scalars(base).all()), "closest"


def collect_demand(jobs: list[JobListing], roles: list[str]) -> dict[str, Demand]:
    demand: dict[str, Demand] = {}
    for job in jobs:
        needed = NEEDED_LEVEL.get(job.seniority, 2)
        groups: dict[int, set[str]] = defaultdict(set)
        for requirement in job.requirements:
            if requirement.any_of_group:
                groups[requirement.any_of_group].add(requirement.skill_key)
        for requirement in job.requirements:
            item = demand.setdefault(requirement.skill_key, Demand(requirement.skill_key))
            item.needed = max(item.needed, needed)
            (item.required_in if requirement.kind == "required" else item.preferred_in).append(job)
            if requirement.any_of_group:
                item.alternatives |= groups[requirement.any_of_group] - {requirement.skill_key}
    if len(jobs) < 3 and roles:
        # Too little evidence from real listings: add the curated role foundation, clearly marked.
        for key in ROLE_BY_KEY[roles[0]].core:
            demand.setdefault(key, Demand(key, needed=2, from_baseline=True))
    return demand


def _covered_by_alternative(item: Demand, skills: dict[str, SkillState]) -> bool:
    return any(k in skills and skills[k].level >= min(item.needed, 2) for k in item.alternatives)


def analyse(db: Session, user_id: str, job: JobListing | None = None) -> dict:
    """Gap report for one job, or for everything the person is aiming at."""
    candidate = load_candidate(db, user_id)
    if job is not None:
        jobs, basis = [job], "job"
    else:
        jobs, basis = target_jobs(db, user_id)
    demand = collect_demand(jobs, candidate.roles if job is None else [])
    return build_report(candidate, jobs, demand, basis) | {"practical": practical_gaps(db, user_id, demand)}


def build_report(candidate: Candidate, jobs: list[JobListing], demand: dict[str, Demand], basis: str) -> dict:
    covered, improve, missing, optional = [], [], [], []
    total = max(1, len(jobs))
    for item in demand.values():
        state = candidate.skills.get(item.skill)
        level = state.level if state else 0
        skill = SKILL_BY_KEY[item.skill]
        weight = (len(item.required_in) + PREFERRED_WEIGHT * len(item.preferred_in)) / total
        if item.from_baseline:
            weight = max(weight, BASELINE_WEIGHT)
        shortfall = max(0, item.needed - level)
        row = {
            "skill": item.skill,
            "name": skill.name,
            "category": skill.category,
            "level": level,
            "level_name": LEVELS[level],
            "needed": item.needed,
            "needed_name": LEVELS[item.needed],
            "verified": bool(state and state.assessed is not None),
            "required_count": len(item.required_in),
            "preferred_count": len(item.preferred_in),
            "job_count": len(jobs),
            "jobs": [{"id": j.id, "title": j.title, "company": j.company.name} for j in (item.required_in + item.preferred_in)[:4]],
            "from_baseline": item.from_baseline,
            "is_fundamental": skill.stage == 1,
            "head_start": _head_start(item.skill, candidate.skills) if level == 0 else "",
            "priority": round(weight * (shortfall / item.needed if item.needed else 0) * (1.15 if skill.stage == 1 else 1), 3),
        }
        row["why"] = explain(row)
        if shortfall == 0:
            covered.append(row)
        elif _covered_by_alternative(item, candidate.skills):
            row["why"] = f"An alternative you already know can satisfy this: {', '.join(SKILL_BY_KEY[k].name for k in sorted(item.alternatives) if k in candidate.skills)}."
            optional.append(row)
        elif not item.required_in and not item.from_baseline:
            optional.append(row)
        elif level:
            improve.append(row)
        else:
            missing.append(row)
    for rows in (improve, missing, optional):
        rows.sort(key=lambda r: (-r["priority"], r["name"]))
    covered.sort(key=lambda r: (-r["required_count"], r["name"]))
    needed = len(covered) + len(improve) + len(missing)
    return {
        "basis": basis,
        "jobs": [{"id": j.id, "title": j.title, "company": j.company.name} for j in jobs],
        "covered": covered,
        "improve": improve,
        "missing": missing,
        "optional": optional,
        "fundamentals": [r for r in missing + improve if r["is_fundamental"]],
        "coverage": round(100 * len(covered) / needed) if needed else None,
        "prerequisites": missing_prerequisites([r["skill"] for r in missing + improve], candidate.skills),
    }


def explain(row: dict) -> str:
    where = ", ".join(dict.fromkeys(j["company"] for j in row["jobs"][:3]))
    if row["from_baseline"] and not row["required_count"]:
        return "Part of the usual foundation for your target role. Select real jobs to replace this with evidence."
    parts = []
    if row["required_count"]:
        noun = "job" if row["job_count"] == 1 else "jobs"
        parts.append(f"Required in {row['required_count']} of {row['job_count']} {noun} you are aiming at" if row["job_count"] > 1 else "Listed as a requirement")
    if row["preferred_count"]:
        parts.append(f"{'preferred' if parts else 'Preferred'} in {row['preferred_count']}" if row["job_count"] > 1 else "Listed as preferred")
    text = " and ".join(parts) + (f", including {where}." if row["job_count"] > 1 and where else ".")
    if row["head_start"]:
        text += f" {row['head_start']}"
    return text


def _head_start(key: str, skills: dict[str, SkillState]) -> str:
    for group in RELATED_GROUPS:
        if key in group:
            known = next((k for k in sorted(group) if k != key and k in skills and skills[k].level >= 2), None)
            if known:
                return f"Your {SKILL_BY_KEY[known].name} experience gives you a head start."
    return ""


def missing_prerequisites(keys: list[str], skills: dict[str, SkillState]) -> list[dict]:
    """Foundations needed before the listed skills that the person has not covered."""
    wanted = set(keys)
    result: dict[str, str] = {}

    def visit(key: str) -> None:
        for parent in SKILL_BY_KEY[key].needs:
            if parent not in wanted and parent not in result and (parent not in skills or skills[parent].level == 0):
                result[parent] = key
                visit(parent)

    for key in keys:
        visit(key)
    return [{"skill": k, "name": SKILL_BY_KEY[k].name, "needed_for": SKILL_BY_KEY[v].name} for k, v in result.items()]


def practical_gaps(db: Session, user_id: str, demand: dict[str, Demand]) -> list[dict]:
    """Skills the person claims and jobs ask for, without any project or repository behind them."""
    rows = db.scalars(select(CandidateSkill).where(CandidateSkill.user_id == user_id).options(selectinload(CandidateSkill.evidence))).all()
    shown = {k for p in db.scalars(select(Project).where(Project.user_id == user_id)) for k in p.skills}
    shown |= {child for key in shown for child in IMPLIED.get(key, ())}
    return [
        {"skill": r.skill_key, "name": SKILL_BY_KEY[r.skill_key].name}
        for r in rows
        if r.skill_key in demand and r.skill_key not in shown and not any(e.kind in ("project", "github") for e in r.evidence)
    ]
