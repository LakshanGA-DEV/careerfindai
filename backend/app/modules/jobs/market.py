"""What the open listings of a role ask for, counted from the stored listings. Nothing is estimated."""

from collections import Counter
from statistics import median

from sqlalchemy import exists, select
from sqlalchemy.orm import Session, selectinload

from app.data.places import codes_covering
from app.data.skills import SKILL_BY_KEY
from app.db.models import JobListing, JobPlace
from app.modules.jobs.ingest import still_open

EXPERIENCE_BANDS = (("No minimum stated", None, None), ("0-1 years", 0, 1), ("2-3 years", 1.01, 3), ("4-6 years", 3.01, 6), ("7 years or more", 6.01, 99))
MIN_PAY_SAMPLES = 3


def market(db: Session, role: str, country: str) -> dict:
    query = select(JobListing).where(still_open(), JobListing.role_key == role).options(selectinload(JobListing.requirements), selectinload(JobListing.places))
    if country:
        query = query.where(exists().where(JobPlace.job_id == JobListing.id, JobPlace.country.in_(codes_covering(country))))
    jobs = db.scalars(query.order_by(JobListing.id)).all()
    readable = [j for j in jobs if j.requirements]
    required: Counter[str] = Counter()
    preferred: Counter[str] = Counter()
    for job in readable:
        for item in job.requirements:
            (required if item.kind == "required" else preferred)[item.skill_key] += 1
    total = required + preferred
    pay: dict[str, list[tuple[float, float]]] = {}
    for job in jobs:
        if job.salary_min and job.salary_max and job.salary_period == "year":
            pay.setdefault(job.salary_currency, []).append((job.salary_min, job.salary_max))
    cities = Counter(p.city for j in jobs for p in j.places if p.city and (not country or p.country == country))
    bands = []
    for name, low, high in EXPERIENCE_BANDS:
        count = sum(j.min_years is None if low is None else j.min_years is not None and low <= j.min_years <= high for j in jobs)
        bands.append({"name": name, "count": count})
    return {
        "total": len(jobs), "readable": len(readable), "companies": len({j.company_id for j in jobs}),
        "skills": [
            {"skill": key, "name": SKILL_BY_KEY[key].name, "count": count, "required": required[key], "share": round(100 * count / len(readable))}
            for key, count in sorted(total.items(), key=lambda i: (-i[1], -required[i[0]], i[0]))[:18]
        ],
        "experience": bands,
        "levels": _counts(j.seniority for j in jobs), "arrangements": _counts(j.arrangement for j in jobs),
        "cities": [{"name": n, "count": c} for n, c in sorted(cities.items(), key=lambda i: (-i[1], i[0]))[:8]],
        "employers": [{"slug": s, "name": n, "count": c} for (s, n), c in Counter((j.company.slug, j.company.name) for j in jobs).most_common(8)],
        "pay": [
            {"currency": currency, "count": len(rows), "low": median(r[0] for r in rows), "high": median(r[1] for r in rows)}
            for currency, rows in sorted(pay.items(), key=lambda i: -len(i[1])) if len(rows) >= MIN_PAY_SAMPLES
        ],
        "pay_stated": sum(j.salary_max is not None for j in jobs),
    }


def _counts(values) -> list[dict]:
    return [{"name": n, "count": c} for n, c in Counter(values).most_common()]
