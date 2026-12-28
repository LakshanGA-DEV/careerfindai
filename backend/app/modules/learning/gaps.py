"""Compares a candidate with the jobs they care about and ranks what to learn next."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.data.roles import ROLE_BY_KEY
from app.data.skills import IMPLIED, LEVELS, RELATED_GROUPS, SKILL_BY_KEY
from app.db.models import CandidateSkill, JobListing, MatchResult, Project, SavedJob
from app.modules.jobs.ingest import still_open
from app.modules.matching.engine import NEEDED_LEVEL, Candidate, SkillState
from app.modules.matching.service import ensure_matches, load_candidate

SHORTLIST_SIZE = 12
PREFERRED_WEIGHT = 0.35
BASELINE_WEIGHT = 0.5


@dataclass
class Demand:
    skill: str
    needed: int = 1
    levels: list[int] = field(default_factory=list)
    required_in: list[JobListing] = field(default_factory=list)
    preferred_in: list[JobListing] = field(default_factory=list)
    alternatives: set[str] = field(default_factory=set)
    instead_of: set[str] = field(default_factory=set)  # this skill would do in place of these
    from_baseline: bool = False


def target_jobs(db: Session, user_id: str) -> tuple[list[JobListing], str]:
    """Jobs the analysis is based on: the person's selected jobs, or their closest matches."""
    options = (selectinload(JobListing.requirements), selectinload(JobListing.places))
    selected = db.scalars(
        select(JobListing)
        .join(SavedJob, SavedJob.job_id == JobListing.id)
        .where(SavedJob.user_id == user_id, SavedJob.is_target.is_(True), still_open())
        .options(*options)
    ).all()
    if selected:
        return list(selected), "selected"
    ensure_matches(db, user_id)
    base = (
        select(JobListing)
        .join(MatchResult, MatchResult.job_id == JobListing.id)
        .where(MatchResult.user_id == user_id, MatchResult.role_fit >= 1.0, MatchResult.eligibility != "blocked", still_open())
        .order_by(MatchResult.in_region.desc(), MatchResult.score.desc())
        .limit(SHORTLIST_SIZE)
        .options(*options)
    )
    return list(db.scalars(base).all()), "closest"


def collect_demand(jobs: list[JobListing], roles: list[str], skills: dict[str, SkillState] | None = None, chosen: bool = True) -> dict[str, Demand]:
    """What the jobs ask for, per skill. "Java, Go or Python" asks for one of them, so only one is counted.

    `chosen` says the person picked these jobs. Then the most demanding one sets the level. Otherwise the usual level does,
    so a single senior listing among the closest matches does not raise the bar for everything.
    """
    skills = skills or {}
    demand: dict[str, Demand] = {}
    choices: list[tuple[JobListing, str, list[str]]] = []

    def count(job: JobListing, key: str, kind: str) -> Demand:
        item = demand.setdefault(key, Demand(key))
        item.levels.append(NEEDED_LEVEL.get(job.seniority, 2))
        (item.required_in if kind == "required" else item.preferred_in).append(job)
        return item

    for job in jobs:
        groups: dict[tuple[int, str], list[str]] = defaultdict(list)
        for requirement in job.requirements:
            if requirement.any_of_group:
                groups[(requirement.any_of_group, requirement.kind)].append(requirement.skill_key)
            else:
                count(job, requirement.skill_key, requirement.kind)
        choices += [(job, kind, keys) for (_, kind), keys in groups.items()]
    core = ROLE_BY_KEY[roles[0]].core if roles else ()
    asked = {key: len(item.required_in) for key, item in demand.items()}
    options = Counter(key for _, _, keys in choices for key in keys)
    for job, kind, keys in choices:
        # The option you know best, then what other jobs insist on, your role's basics, the most common option, and the quicker one to learn.
        best = min(keys, key=lambda k: (-(skills[k].level if k in skills else 0), -asked.get(k, 0), k not in core, -options[k], SKILL_BY_KEY[k].hours, k))
        count(job, best, kind).alternatives.update(set(keys) - {best})
        for key in keys:
            if key != best:
                demand.setdefault(key, Demand(key)).instead_of.add(best)
    for item in demand.values():
        if item.levels:
            item.needed = max(item.levels) if chosen else sorted(item.levels)[len(item.levels) // 2]
    if len(jobs) < 3 and roles:
        # Too little evidence from real listings: add the curated role foundation, clearly marked.
        for key in ROLE_BY_KEY[roles[0]].core:
            item = demand.setdefault(key, Demand(key, needed=2, from_baseline=True))
            if not item.required_in and not item.preferred_in:
                item.needed, item.from_baseline = 2, True
    return demand


def analyse(db: Session, user_id: str, job: JobListing | None = None) -> dict:
    """Gap report for one job, or for everything the person is aiming at."""
    candidate = load_candidate(db, user_id)
    if job is not None:
        jobs, basis = [job], "job"
    else:
        jobs, basis = target_jobs(db, user_id)
    demand = collect_demand(jobs, candidate.roles if job is None else [], candidate.skills, chosen=basis != "closest")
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
        elif item.instead_of and not item.required_in and not item.from_baseline:
            others = " or ".join(SKILL_BY_KEY[k].inline for k in sorted(item.instead_of))
            row["why"] = f"The listings accept {others} instead, so you do not need both."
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
        return "Part of the usual foundation for your target role."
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
                return f"Your {SKILL_BY_KEY[known].inline} experience gives you a head start."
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
