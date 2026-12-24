from fastapi import APIRouter

from app.data.coding_problems import PROBLEMS
from app.data.companies import CATEGORIES
from app.data.interview_bank import ALL_QUESTIONS
from app.data.places import CITIES, COUNTRY_NAMES
from app.data.quizzes import QUIZZES
from app.data.roles import ROLES
from app.data.skills import LEVELS, SKILLS

router = APIRouter(prefix="/catalog", tags=["catalog"])

EXPERIENCE = [
    {"key": "fresher", "name": "Fresher", "years": 0},
    {"key": "internship", "name": "Internship experience", "years": 0},
    {"key": "under-1", "name": "Less than 1 year", "years": 0.5},
    {"key": "1-2", "name": "1-2 years", "years": 1.5},
    {"key": "3-5", "name": "3-5 years", "years": 4},
    {"key": "6-10", "name": "6-10 years", "years": 8},
    {"key": "10-plus", "name": "More than 10 years", "years": 12},
]


@router.get("")
def catalog() -> dict:
    """Everything the forms need: roles, skills, levels, experience bands, countries and cities."""
    return {
        "roles": [{"key": r.key, "title": r.title, "core": r.core} for r in sorted(ROLES, key=lambda r: r.title)],
        "skills": [
            {"key": s.key, "name": s.name, "category": s.category, "aliases": [a.removeprefix("=") for a in s.aliases if not a.startswith("re:")]}
            for s in sorted(SKILLS, key=lambda s: s.name.lower())
            if s.key != "communication"
        ],
        "levels": [{"value": v, "name": n} for v, n in LEVELS.items() if v],
        "experience": EXPERIENCE,
        "countries": [{"code": c, "name": n} for c, n in sorted(COUNTRY_NAMES.items(), key=lambda i: i[1])],
        "cities": [{"name": city, "country": country} for city, (country, _) in sorted(CITIES.items())],
        "company_categories": [{"key": k, "name": n} for k, n in CATEGORIES.items()],
        "practice": {"checks": sum(len(pool) for pool in QUIZZES.values()), "interviews": len(ALL_QUESTIONS) + len(PROBLEMS)},
    }
