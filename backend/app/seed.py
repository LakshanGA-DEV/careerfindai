"""Loads the curated catalogue into the database. Safe to run on every start."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.data.companies import AGGREGATORS, COMPANIES, HIRING_RESEARCH, READ_ON
from app.data.skills import SKILLS
from app.db.models import (
    Company,
    CompanyCategory,
    CompanyResearch,
    JobSource,
    LearningResource,
    Skill,
    SkillPrerequisite,
)


def seed(db: Session) -> None:
    _skills(db)
    _companies(db)
    _sources(db)
    db.commit()


def _skills(db: Session) -> None:
    known = {s.key: s for s in db.scalars(select(Skill))}
    for item in SKILLS:
        row = known.get(item.key) or Skill(key=item.key)
        row.name, row.category, row.stage, row.base_hours, row.aliases = item.name, item.category, item.stage, item.hours, list(item.aliases)
        db.add(row)
    db.flush()
    links = {(p.skill_key, p.requires_key) for p in db.scalars(select(SkillPrerequisite))}
    urls = {(r.skill_key, r.url) for r in db.scalars(select(LearningResource))}
    for item in SKILLS:
        for parent in item.needs:
            if (item.key, parent) not in links:
                db.add(SkillPrerequisite(skill_key=item.key, requires_key=parent))
        title, url, publisher = item.resource
        if (item.key, url) not in urls:
            db.add(LearningResource(skill_key=item.key, title=title, url=url, publisher=publisher))


def _companies(db: Session) -> None:
    """Add missing companies. Records edited by an administrator are left as they are."""
    known = set(db.scalars(select(Company.slug)))
    for item in COMPANIES:
        if item["slug"] in known:
            continue
        company = Company(
            slug=item["slug"], name=item["name"], industry=item["industry"], headquarters=item["headquarters"], website=item["website"], careers_url=item["careers_url"],
            description=item["description"], tech_areas=item["tech_areas"], typical_roles=item["typical_roles"], source_url=item["website"], origin="curated",
        )
        company.categories = [CompanyCategory(category=c) for c in item["categories"]]
        company.research = [
            CompanyResearch(position=i, stage=r["stage"], title=r["title"], summary=r["summary"], applies_to=r["applies_to"], source_url=r["source_url"], verified_at=READ_ON)
            for i, r in enumerate(HIRING_RESEARCH.get(item["slug"], []))
        ]
        db.add(company)
    db.flush()


def _sources(db: Session) -> None:
    known = {(s.provider, s.board) for s in db.scalars(select(JobSource))}
    companies = {c.slug: c.id for c in db.scalars(select(Company))}
    hours = get_settings().default_sync_hours
    wanted = [(p, b, companies[c["slug"]], hours) for c in COMPANIES if c["feed"] for p, b in [c["feed"]]]
    wanted += [(a["provider"], a["board"], None, a["interval_hours"]) for a in AGGREGATORS]
    if get_settings().demo_data:
        wanted.append(("demo", "demo", None, 24))
    for provider, board, company_id, interval in wanted:
        if (provider, board) not in known:
            db.add(JobSource(provider=provider, board=board, company_id=company_id, interval_hours=interval))
