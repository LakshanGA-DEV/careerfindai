from datetime import datetime

from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Skill(Base):
    __tablename__ = "skills"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    category: Mapped[str] = mapped_column(String(30), index=True)
    stage: Mapped[int]
    base_hours: Mapped[int]
    aliases: Mapped[list] = mapped_column(JSON, default=list)


class SkillPrerequisite(Base):
    __tablename__ = "skill_prerequisites"

    skill_key: Mapped[str] = mapped_column(ForeignKey("skills.key", ondelete="CASCADE"), primary_key=True)
    requires_key: Mapped[str] = mapped_column(ForeignKey("skills.key", ondelete="CASCADE"), primary_key=True)


class LearningResource(Base):
    __tablename__ = "learning_resources"

    id: Mapped[int] = mapped_column(primary_key=True)
    skill_key: Mapped[str] = mapped_column(ForeignKey("skills.key", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    url: Mapped[str] = mapped_column(String(400))
    publisher: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(20), default="documentation")
    active: Mapped[bool] = mapped_column(default=True)
    last_checked_at: Mapped[datetime | None]
    last_check_status: Mapped[int | None]

    __table_args__ = (UniqueConstraint("skill_key", "url"),)


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    website: Mapped[str] = mapped_column(String(300), default="")
    careers_url: Mapped[str] = mapped_column(String(300), default="")
    industry: Mapped[str] = mapped_column(String(80), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    headquarters: Mapped[str] = mapped_column(String(120), default="")
    tech_areas: Mapped[list] = mapped_column(JSON, default=list)
    typical_roles: Mapped[list] = mapped_column(JSON, default=list)
    source_url: Mapped[str] = mapped_column(String(300), default="")
    # curated = written for this project; provider = created from a job feed, so facts are limited to the feed.
    origin: Mapped[str] = mapped_column(String(12), default="curated")
    verified_at: Mapped[datetime | None]
    is_demo: Mapped[bool] = mapped_column(default=False)

    categories: Mapped[list["CompanyCategory"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    research: Mapped[list["CompanyResearch"]] = relationship(
        cascade="all, delete-orphan", order_by="CompanyResearch.position"
    )


class CompanyCategory(Base):
    """Employer type. Independent of how ready a candidate is for the employer's vacancies."""

    __tablename__ = "company_categories"

    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), primary_key=True)
    category: Mapped[str] = mapped_column(String(30), primary_key=True, index=True)


class CompanyResearch(Base):
    """A publicly documented hiring stage, with the official page it was taken from."""

    __tablename__ = "company_research"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    position: Mapped[int]
    stage: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(120))
    summary: Mapped[str] = mapped_column(Text)
    applies_to: Mapped[str] = mapped_column(String(160), default="")
    source_url: Mapped[str] = mapped_column(String(300))
    verified_at: Mapped[datetime]
