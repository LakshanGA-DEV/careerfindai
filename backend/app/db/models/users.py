from datetime import date, datetime

from sqlalchemy import JSON, CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAt, new_id, utcnow


class User(Base, CreatedAt):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10), default="user")
    resume_consent_at: Mapped[datetime | None]
    github_consent_at: Mapped[datetime | None]

    __table_args__ = (CheckConstraint("role in ('user','admin')", name="role_valid"),)


class AuthSession(Base, CreatedAt):
    __tablename__ = "auth_sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(index=True)


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    experience_category: Mapped[str] = mapped_column(String(20), default="fresher")
    years_total: Mapped[float] = mapped_column(default=0)
    years_relevant: Mapped[float] = mapped_column(default=0)
    current_field: Mapped[str] = mapped_column(String(80), default="")
    github_url: Mapped[str] = mapped_column(String(300), default="")
    portfolio_url: Mapped[str] = mapped_column(String(300), default="")
    linkedin_url: Mapped[str] = mapped_column(String(300), default="")
    # Bumped whenever an input of the matching engine changes; matches are recomputed when it moves.
    revision: Mapped[int] = mapped_column(default=1)
    matched_revision: Mapped[int] = mapped_column(default=0)
    matched_jobs_revision: Mapped[int] = mapped_column(default=-1)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)

    __table_args__ = (
        CheckConstraint("years_total >= 0 and years_total <= 60", name="years_total_range"),
        CheckConstraint("years_relevant >= 0 and years_relevant <= years_total", name="years_relevant_range"),
    )


class CandidatePreferences(Base):
    __tablename__ = "candidate_preferences"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    country: Mapped[str] = mapped_column(String(2), default="")
    cities: Mapped[list] = mapped_column(JSON, default=list)
    work_countries: Mapped[list] = mapped_column(JSON, default=list)
    arrangements: Mapped[list] = mapped_column(JSON, default=list)
    salary_min: Mapped[float | None]
    salary_currency: Mapped[str] = mapped_column(String(3), default="")
    minutes_per_day: Mapped[int] = mapped_column(default=60)
    study_days: Mapped[list] = mapped_column(JSON, default=lambda: [0, 1, 2, 3, 4])
    preferred_time: Mapped[str] = mapped_column(String(12), default="evening")
    revision_day: Mapped[int | None] = mapped_column(default=4)
    target_date: Mapped[date | None]
    blocked_dates: Mapped[list] = mapped_column(JSON, default=list)


class TargetRole(Base):
    __tablename__ = "target_roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role_key: Mapped[str] = mapped_column(String(40))
    is_primary: Mapped[bool] = mapped_column(default=False)

    __table_args__ = (UniqueConstraint("user_id", "role_key"),)


class Experience(Base):
    """One period of experience. Kinds are kept apart because they do not count equally."""

    __tablename__ = "experiences"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(120))
    organisation: Mapped[str] = mapped_column(String(120), default="")
    months: Mapped[int]
    relevant: Mapped[bool] = mapped_column(default=True)
    production: Mapped[bool] = mapped_column(default=False)


class Project(Base, CreatedAt):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str] = mapped_column(String(300), default="")
    kind: Mapped[str] = mapped_column(String(20), default="personal")
    skills: Mapped[list] = mapped_column(JSON, default=list)


class CandidateSkill(Base):
    __tablename__ = "candidate_skills"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    skill_key: Mapped[str] = mapped_column(ForeignKey("skills.key"), index=True)
    claimed_level: Mapped[int]
    assessed_level: Mapped[int | None]
    assessed_at: Mapped[datetime | None]
    source: Mapped[str] = mapped_column(String(20), default="manual")

    evidence: Mapped[list["SkillEvidence"]] = relationship(
        back_populates="candidate_skill", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        UniqueConstraint("user_id", "skill_key"),
        CheckConstraint("claimed_level between 1 and 4", name="claimed_range"),
        CheckConstraint("assessed_level is null or assessed_level between 0 and 4", name="assessed_range"),
    )


class SkillEvidence(Base, CreatedAt):
    __tablename__ = "skill_evidence"

    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_skill_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_skills.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(20))
    detail: Mapped[str] = mapped_column(String(400))
    reference: Mapped[str] = mapped_column(String(300), default="")

    candidate_skill: Mapped[CandidateSkill] = relationship(back_populates="evidence")


class UploadedDocument(Base, CreatedAt):
    __tablename__ = "uploaded_documents"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(160))
    media_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int]
    sha256: Mapped[str] = mapped_column(String(64))
    storage_key: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(Text, default="")
    extraction: Mapped[dict] = mapped_column(JSON, default=dict)
    confirmed_at: Mapped[datetime | None]

    __table_args__ = (UniqueConstraint("user_id", "sha256"),)


class ResumeEvaluation(Base, CreatedAt):
    __tablename__ = "resume_evaluations"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("uploaded_documents.id", ondelete="CASCADE"))
    job_id: Mapped[str] = mapped_column(ForeignKey("job_listings.id", ondelete="CASCADE"))
    score: Mapped[int]
    report: Mapped[dict] = mapped_column(JSON)
