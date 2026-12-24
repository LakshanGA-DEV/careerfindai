from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAt, new_id, utcnow
from app.db.models.catalog import Company


class JobSource(Base, CreatedAt):
    """One configured feed, such as a single company's board on one provider."""

    __tablename__ = "job_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(30))
    board: Mapped[str] = mapped_column(String(120))
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"))
    enabled: Mapped[bool] = mapped_column(default=True)
    interval_hours: Mapped[int] = mapped_column(default=12)
    last_attempt_at: Mapped[datetime | None]
    last_success_at: Mapped[datetime | None]
    last_error: Mapped[str] = mapped_column(String(400), default="")
    consecutive_failures: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None]

    company: Mapped[Company | None] = relationship()

    __table_args__ = (UniqueConstraint("provider", "board"),)


class JobSyncRun(Base):
    __tablename__ = "job_sync_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("job_sources.id", ondelete="CASCADE"), index=True)
    started_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)
    finished_at: Mapped[datetime | None]
    status: Mapped[str] = mapped_column(String(12), default="running")
    fetched: Mapped[int] = mapped_column(default=0)
    created: Mapped[int] = mapped_column(default=0)
    updated: Mapped[int] = mapped_column(default=0)
    unchanged: Mapped[int] = mapped_column(default=0)
    expired: Mapped[int] = mapped_column(default=0)
    duplicates: Mapped[int] = mapped_column(default=0)
    out_of_scope: Mapped[int] = mapped_column(default=0)
    error: Mapped[str] = mapped_column(String(400), default="")

    source: Mapped[JobSource] = relationship()


class JobListing(Base, CreatedAt):
    __tablename__ = "job_listings"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    source_id: Mapped[int] = mapped_column(ForeignKey("job_sources.id", ondelete="CASCADE"), index=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    external_id: Mapped[str] = mapped_column(String(120))
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    duplicate_of_id: Mapped[str | None] = mapped_column(
        ForeignKey("job_listings.id", ondelete="SET NULL"), index=True
    )

    title: Mapped[str] = mapped_column(String(300))
    role_key: Mapped[str] = mapped_column(String(40), index=True)
    seniority: Mapped[str] = mapped_column(String(12))
    location_text: Mapped[str] = mapped_column(String(300), default="")
    arrangement: Mapped[str] = mapped_column(String(12), default="unspecified", index=True)
    employment_type: Mapped[str] = mapped_column(String(40), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    # Some providers only return a snippet; requirements read from it are incomplete.
    description_is_partial: Mapped[bool] = mapped_column(default=False)
    min_years: Mapped[float | None]
    max_years: Mapped[float | None]
    sponsorship: Mapped[str | None] = mapped_column(String(16))
    authorisation_note: Mapped[str] = mapped_column(String(400), default="")

    salary_min: Mapped[float | None]
    salary_max: Mapped[float | None]
    salary_currency: Mapped[str] = mapped_column(String(3), default="")
    salary_period: Mapped[str] = mapped_column(String(10), default="")
    salary_kind: Mapped[str] = mapped_column(String(20), default="")

    apply_url: Mapped[str] = mapped_column(String(600))
    source_url: Mapped[str] = mapped_column(String(600))
    published_at: Mapped[datetime | None]
    deadline_at: Mapped[datetime | None]
    first_seen_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)
    retrieved_at: Mapped[datetime] = mapped_column(default=utcnow)
    verified_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)
    expired_at: Mapped[datetime | None] = mapped_column(index=True)
    content_hash: Mapped[str] = mapped_column(String(64))
    is_demo: Mapped[bool] = mapped_column(default=False)

    company: Mapped[Company] = relationship(lazy="joined")
    source: Mapped[JobSource] = relationship(lazy="joined")
    requirements: Mapped[list["JobSkillRequirement"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="JobSkillRequirement.id"
    )
    places: Mapped[list["JobPlace"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)

    __table_args__ = (
        UniqueConstraint("source_id", "external_id"),
        Index("ix_job_listings_open", "expired_at", "duplicate_of_id", "role_key"),
    )


class JobPlace(Base):
    __tablename__ = "job_places"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("job_listings.id", ondelete="CASCADE"), index=True)
    country: Mapped[str] = mapped_column(String(2), default="", index=True)
    city: Mapped[str] = mapped_column(String(80), default="", index=True)


class JobSkillRequirement(Base):
    __tablename__ = "job_skill_requirements"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("job_listings.id", ondelete="CASCADE"), index=True)
    skill_key: Mapped[str] = mapped_column(ForeignKey("skills.key"), index=True)
    kind: Mapped[str] = mapped_column(String(10))
    # Skills sharing a group are alternatives ("Java, Go or Python"): one of them is enough.
    any_of_group: Mapped[int | None]
    evidence: Mapped[str] = mapped_column(String(300), default="")

    __table_args__ = (
        UniqueConstraint("job_id", "skill_key"),
        CheckConstraint("kind in ('required','preferred')", name="kind_valid"),
    )


class MatchResult(Base):
    __tablename__ = "match_results"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("job_listings.id", ondelete="CASCADE"), primary_key=True)
    score: Mapped[int]
    readiness: Mapped[str] = mapped_column(String(12), index=True)
    eligibility: Mapped[str] = mapped_column(String(12))
    in_region: Mapped[bool] = mapped_column(default=True)
    role_fit: Mapped[float]
    explanation: Mapped[dict] = mapped_column(JSON)
    computed_at: Mapped[datetime] = mapped_column(default=utcnow)


class SavedJob(Base, CreatedAt):
    __tablename__ = "saved_jobs"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("job_listings.id", ondelete="CASCADE"), primary_key=True)
    # Selected jobs shape the skill-gap analysis and the learning plan.
    is_target: Mapped[bool] = mapped_column(default=True)

    job: Mapped[JobListing] = relationship()


class SavedCompany(Base, CreatedAt):
    __tablename__ = "saved_companies"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), primary_key=True)

    company: Mapped[Company] = relationship()


class Application(Base, CreatedAt):
    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("job_listings.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(12), default="interested")
    notes: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)

    job: Mapped[JobListing] = relationship()
    events: Mapped[list["ApplicationEvent"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="ApplicationEvent.id"
    )

    __table_args__ = (UniqueConstraint("user_id", "job_id"),)


class ApplicationEvent(Base, CreatedAt):
    __tablename__ = "application_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[str] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(12))


class JobAlert(Base, CreatedAt):
    __tablename__ = "job_alerts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    filters: Mapped[dict] = mapped_column(JSON, default=dict)
    min_score: Mapped[int] = mapped_column(default=50)
    enabled: Mapped[bool] = mapped_column(default=True)
    checked_at: Mapped[datetime] = mapped_column(default=utcnow)


class Notification(Base, CreatedAt):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(String(400), default="")
    link: Mapped[str] = mapped_column(String(200), default="")
    dedupe_key: Mapped[str] = mapped_column(String(120))
    read_at: Mapped[datetime | None]

    __table_args__ = (UniqueConstraint("user_id", "dedupe_key"),)
