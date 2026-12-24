"""Deterministic, explainable compatibility between one candidate and one job.

Pure functions only: no database, no network, no language model. The same inputs always give the same result.
See docs/MATCHING_ALGORITHM.md for the reasoning behind every rule.
"""

from dataclasses import dataclass, field

from app.core.config import MatchWeights
from app.data.places import CURRENCY_BY_COUNTRY, covers, place_label
from app.data.roles import ROLE_BY_KEY
from app.data.skills import IMPLIED, LEVELS, RELATED_GROUPS, SKILL_BY_KEY

# Level a role usually needs for each required skill (1 beginner ... 4 expert).
NEEDED_LEVEL = {"intern": 1, "junior": 1, "unstated": 2, "mid": 2, "senior": 3, "principal": 3}
# Years assumed when a listing names a seniority but no number.
ASSUMED_YEARS = {"intern": 0.0, "junior": 0.0, "mid": 2.0, "senior": 5.0, "principal": 8.0}

# How much one year of each kind of experience counts towards a stated requirement.
EXPERIENCE_WEIGHT = {
    "professional": 1.0,
    "freelance": 0.7,
    "internship": 0.5,
    "open_source": 0.3,
    "academic": 0.2,
    "personal": 0.2,
}
UNRELATED_WEIGHT = 0.25
MAX_UNRELATED_YEARS = 1.0
MAX_NON_PROFESSIONAL_YEARS = 1.5

SELF_REPORTED_CONFIDENCE = 0.85  # a claimed level counts a little less than one shown in an assessment
RELATED_CREDIT = 0.4
REQUIRED_SHARE = 0.8  # share of the technical score driven by required skills when preferred ones exist

ACCESSIBLE_SCORE, TARGET_SCORE = 70, 50
ACCESSIBLE_COVERAGE, TARGET_COVERAGE = 0.65, 0.35
TARGET_MAX_GAP_YEARS = 1.5
BLOCKING_GAP_YEARS = 3.0


@dataclass(frozen=True)
class SkillState:
    level: int
    claimed: int
    assessed: int | None
    has_evidence: bool
    inferred_from: str = ""


@dataclass
class Candidate:
    roles: list[str]
    category: str
    skills: dict[str, SkillState]
    years_professional_relevant: float
    years_professional_total: float
    other_months: dict[str, float] = field(default_factory=dict)  # kind -> months
    country: str = ""
    work_countries: list[str] = field(default_factory=list)
    cities: list[str] = field(default_factory=list)
    arrangements: list[str] = field(default_factory=list)
    salary_min: float | None = None
    salary_currency: str = ""


@dataclass
class JobRequirement:
    skill: str
    required: bool
    group: int | None = None


@dataclass
class Job:
    role: str
    seniority: str
    requirements: list[JobRequirement]
    min_years: float | None = None
    max_years: float | None = None
    places: list[tuple[str, str]] = field(default_factory=list)
    arrangement: str = "unspecified"
    sponsorship: str | None = None
    salary_max: float | None = None
    salary_currency: str = ""
    salary_period: str = ""
    partial: bool = False


def effective_skills(rows: dict[str, tuple[int, int | None, bool]]) -> dict[str, SkillState]:
    """Combine claimed and assessed levels, then add skills that others clearly include.

    rows: skill -> (claimed level, assessed level or None, has supporting evidence)
    """
    states: dict[str, SkillState] = {}
    for key, (claimed, assessed, evidence) in rows.items():
        # Without an assessment a claim is capped at Advanced: "Expert" has to be shown.
        level = assessed if assessed is not None else min(claimed, 3)
        states[key] = SkillState(level, claimed, assessed, evidence or assessed is not None)
    for key, state in list(states.items()):
        for child in IMPLIED.get(key, ()):
            inferred = max(1, state.level - 1) if state.level else 0
            if inferred and (child not in states or (states[child].inferred_from and states[child].level < inferred)):
                states[child] = SkillState(inferred, 0, None, state.has_evidence, inferred_from=key)
    return states


def relevant_years(candidate: Candidate) -> float:
    """Professional years plus partial, capped credit for everything else."""
    other = sum(EXPERIENCE_WEIGHT.get(kind, 0) * months / 12 for kind, months in candidate.other_months.items())
    unrelated = max(0.0, candidate.years_professional_total - candidate.years_professional_relevant)
    transferable = min(MAX_UNRELATED_YEARS, unrelated * UNRELATED_WEIGHT)
    return round(candidate.years_professional_relevant + min(MAX_NON_PROFESSIONAL_YEARS, other) + transferable, 2)


def _skill_credit(key: str, needed: int, skills: dict[str, SkillState]) -> tuple[float, str]:
    """Credit between 0 and 1 for one requirement, and how it was met."""
    state = skills.get(key)
    if state and state.level > 0:
        credit = min(1.0, state.level / needed)
        if state.assessed is None:
            credit *= SELF_REPORTED_CONFIDENCE
        return credit, "met" if state.level >= needed else "improve"
    for group in RELATED_GROUPS:
        if key in group and any(k in skills and skills[k].level >= 2 and not skills[k].inferred_from for k in group if k != key):
            return RELATED_CREDIT, "related"
    return 0.0, "missing"


def _technical(job: Job, skills: dict[str, SkillState]) -> dict:
    needed = NEEDED_LEVEL.get(job.seniority, 2)
    buckets: dict[bool, list[dict]] = {True: [], False: []}
    grouped: dict[tuple[int, bool], list[str]] = {}
    for requirement in job.requirements:
        if requirement.group:
            grouped.setdefault((requirement.group, requirement.required), []).append(requirement.skill)
        else:
            buckets[requirement.required].append(_judge([requirement.skill], needed, skills))
    for (_, required), keys in grouped.items():
        buckets[required].append(_judge(keys, needed, skills))

    def average(items: list[dict]) -> float | None:
        return sum(i["credit"] for i in items) / len(items) if items else None

    required, preferred = average(buckets[True]), average(buckets[False])
    if required is None and preferred is None:
        score = None
    elif required is None:
        score = preferred
    elif preferred is None:
        score = required
    else:
        score = REQUIRED_SHARE * required + (1 - REQUIRED_SHARE) * preferred
    met = sum(1 for i in buckets[True] if i["status"] in ("met", "improve"))
    return {
        "score": score,
        "needed_level": needed,
        "required": buckets[True],
        "preferred": buckets[False],
        "coverage": met / len(buckets[True]) if buckets[True] else None,
    }


def _judge(keys: list[str], needed: int, skills: dict[str, SkillState]) -> dict:
    """Judge a requirement. Alternatives count once, using the candidate's best option."""
    results = [(key, *_skill_credit(key, needed, skills)) for key in keys]
    key, credit, status = max(results, key=lambda r: r[1])
    state = skills.get(key)
    return {
        "skill": key,
        "name": " or ".join(SKILL_BY_KEY[k].name for k in keys) if len(keys) > 1 else SKILL_BY_KEY[key].name,
        "options": keys,
        "status": status,
        "credit": round(credit, 3),
        "level": state.level if state else 0,
        "verified": bool(state and state.assessed is not None),
        "evidence": bool(state and state.has_evidence),
        "inferred_from": SKILL_BY_KEY[state.inferred_from].name if state and state.inferred_from else "",
    }


def _experience(job: Job, candidate: Candidate) -> dict:
    years = relevant_years(candidate)
    needed = job.min_years if job.min_years is not None else ASSUMED_YEARS.get(job.seniority)
    result = {"candidate_years": years, "required_years": job.min_years, "stated": job.min_years is not None}
    if needed is None:
        return result | {"score": 0.7, "gap": 0.0, "summary": "The listing does not say how much experience it needs."}
    gap = round(max(0.0, needed - years), 2)
    if gap == 0:
        over = job.max_years is not None and years > job.max_years + 3
        score = 0.7 if over else 1.0
        summary = (
            "You have noticeably more experience than this role asks for."
            if over
            else "No previous full-time experience is needed."
            if needed == 0
            else "Your relevant experience covers what is asked."
        )
    else:
        score = max(0.0, 1 - gap / max(needed, 2.0))
        summary = f"The role {'asks for' if job.min_years is not None else 'usually needs'} {_years(needed)}; your relevant experience counts as {_years(years)}."
    return result | {"score": round(score, 3), "gap": gap, "summary": summary}


def _years(value: float) -> str:
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return f"{text} year" if text == "1" else f"{text} years"


def _role(job: Job, candidate: Candidate) -> tuple[float, str]:
    if not candidate.roles:
        return 0.5, "Choose a target role to sharpen this."
    if job.role in candidate.roles:
        return 1.0, f"Matches your target role, {ROLE_BY_KEY[job.role].title}."
    for role in candidate.roles:
        if job.role in ROLE_BY_KEY[role].related:
            return 0.6, f"{ROLE_BY_KEY[job.role].title} is close to {ROLE_BY_KEY[role].title}."
    return 0.2, f"{ROLE_BY_KEY[job.role].title} is a different direction from your target role."


def _evidence(technical: dict) -> tuple[float | None, str]:
    items = technical["required"] or technical["preferred"]
    if not items:
        return None, "No skills could be read from the listing."
    shown = [i["name"] for i in items if i["evidence"]]
    if not shown:
        return 0.0, "None of the listed skills is backed by a project, repository or assessment yet."
    return len(shown) / len(items), f"Backed by evidence: {', '.join(shown[:5])}."


def _preferences(job: Job, candidate: Candidate) -> tuple[float | None, list[str]]:
    scores: list[float] = []
    notes: list[str] = []
    if candidate.arrangements:
        if job.arrangement == "unspecified":
            notes.append("The listing does not state remote, hybrid or onsite.")
        else:
            fits = job.arrangement in candidate.arrangements
            scores.append(1.0 if fits else 0.0)
            notes.append(f"{job.arrangement.capitalize()} work {'fits' if fits else 'is outside'} your preference.")
    if candidate.cities and job.places:
        cities = {city for _, city in job.places if city}
        fits = bool(cities & set(candidate.cities)) or job.arrangement == "remote"
        scores.append(1.0 if fits else 0.3)
        notes.append("The location fits your preferred cities." if fits else "The location is outside your preferred cities.")
    elif candidate.country and job.places:
        fits = any(covers(country, candidate.country) for country, _ in job.places)
        scores.append(1.0 if fits else 0.0)
        notes.append("Open in your country." if fits else "Not listed in your country.")
    if candidate.salary_min and job.salary_max and job.salary_currency == candidate.salary_currency and job.salary_period == "year":
        fits = job.salary_max >= candidate.salary_min
        scores.append(1.0 if fits else 0.0)
        notes.append("Stated pay reaches your expectation." if fits else "Stated pay is below your expectation.")
    return (sum(scores) / len(scores) if scores else None), notes


def _eligibility(job: Job, candidate: Candidate, gap: float) -> tuple[str, list[dict]]:
    """Hard requirements, judged separately from the score. Unknowns are reported as unknown."""
    checks: list[dict] = []
    allowed = candidate.work_countries or ([candidate.country] if candidate.country else [])
    if job.places and allowed:
        if any(covers(code, country) for code, _ in job.places for country in allowed):
            checks.append({"check": "Location", "status": "pass", "detail": "Open in a country where you can work."})
        else:
            where = ", ".join(dict.fromkeys(place_label(code) for code, _ in job.places if code))
            if job.sponsorship in ("not_offered", "citizens_only"):
                checks.append({"check": "Work authorisation", "status": "fail", "detail": f"Based in {where}, and the listing says it does not sponsor visas or needs citizenship."})
            elif job.sponsorship == "offered":
                checks.append({"check": "Work authorisation", "status": "check", "detail": f"Based in {where}. The listing mentions visa support, so confirm the details."})
            else:
                checks.append({"check": "Work authorisation", "status": "check", "detail": f"Based in {where}. The listing does not say whether visas are sponsored."})
    elif not job.places:
        checks.append({"check": "Location", "status": "check", "detail": "The listing does not give a clear location."})
    if job.sponsorship == "citizens_only" and not any(c["status"] == "fail" for c in checks):
        checks.append({"check": "Citizenship", "status": "check", "detail": "The listing mentions a citizenship or clearance requirement."})
    if job.min_years is not None and gap >= BLOCKING_GAP_YEARS:
        checks.append({"check": "Experience", "status": "fail", "detail": f"Asks for at least {_years(job.min_years)} of experience, well above your current level."})
    if job.seniority == "intern" and candidate.years_professional_total >= 1:
        checks.append({"check": "Internship", "status": "check", "detail": "Internships are often limited to current students. Check the listing."})
    statuses = {c["status"] for c in checks}
    return ("blocked" if "fail" in statuses else "check" if "check" in statuses else "eligible"), checks


def _readiness(score: int, technical: dict, gap: float, eligibility: str, level_known: bool) -> tuple[str, str]:
    coverage = technical["coverage"]
    if eligibility == "blocked":
        return "reach", "A stated requirement is not met today, so this is a longer-term goal."
    if coverage is None:
        if score >= TARGET_SCORE and gap <= TARGET_MAX_GAP_YEARS:
            return "target", "The listing names no required skills, so it is kept as a cautious Target."
        return "reach", "The listing gives too little detail to call this closer than Reach."
    if score >= ACCESSIBLE_SCORE and coverage >= ACCESSIBLE_COVERAGE and gap == 0:
        if not level_known:
            return "target", "You cover the skills it names, but the listing does not say how much experience it needs. Read it closely."
        return "accessible", "You already cover most required skills and the experience asked for."
    if score >= TARGET_SCORE and coverage >= TARGET_COVERAGE and gap <= TARGET_MAX_GAP_YEARS:
        return "target", "You have a solid base here and a manageable list of gaps to close."
    return "reach", "Several requirements are still ahead of you, so expect real preparation time."


def in_region(job: Job, candidate: Candidate) -> bool:
    if not candidate.country or not job.places:
        return True
    return any(covers(code, candidate.country) for code, _ in job.places)


def match(job: Job, candidate: Candidate, weights: MatchWeights) -> dict:
    technical = _technical(job, candidate.skills)
    experience = _experience(job, candidate)
    role_score, role_note = _role(job, candidate)
    evidence_score, evidence_note = _evidence(technical)
    preference_score, preference_notes = _preferences(job, candidate)

    dimensions = {
        "technical": (technical["score"], weights.technical),
        "experience": (experience["score"], weights.experience),
        "role": (role_score, weights.role),
        "evidence": (evidence_score, weights.evidence),
        "preferences": (preference_score, weights.preferences),
    }
    # A dimension without data is left out and the remaining weights are rescaled.
    active = {name: (s, w) for name, (s, w) in dimensions.items() if s is not None}
    total_weight = sum(w for _, w in active.values())
    score = round(100 * sum(s * w for s, w in active.values()) / total_weight)

    eligibility, checks = _eligibility(job, candidate, experience["gap"])
    readiness, reason = _readiness(score, technical, experience["gap"], eligibility, experience["stated"] or job.seniority in ASSUMED_YEARS)
    known = len(technical["required"]) + len(technical["preferred"])
    confidence = "low" if technical["score"] is None or job.partial else "medium" if known < 4 or not experience["stated"] else "high"
    return {
        "score": score,
        "readiness": readiness,
        "readiness_reason": reason,
        "eligibility": eligibility,
        "checks": checks,
        "confidence": confidence,
        "role_fit": role_score,
        "in_region": in_region(job, candidate),
        "dimensions": [
            {
                "key": name,
                "score": None if value is None else round(100 * value),
                "weight": round(100 * weight),
                "effective_weight": round(100 * weight / total_weight, 1) if value is not None else 0,
            }
            for name, (value, weight) in dimensions.items()
        ],
        "skills": {
            "needed_level": LEVELS[technical["needed_level"]],
            "coverage": None if technical["coverage"] is None else round(100 * technical["coverage"]),
            "required": technical["required"],
            "preferred": technical["preferred"],
        },
        "experience": experience,
        "role_note": role_note,
        "evidence_note": evidence_note,
        "preference_notes": preference_notes,
    }


def default_currency(country: str) -> str:
    return CURRENCY_BY_COUNTRY.get(country, "")
