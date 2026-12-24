from datetime import datetime

from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAt, new_id, utcnow


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    mode: Mapped[str] = mapped_column(String(12))
    stage: Mapped[str] = mapped_column(String(40), default="")
    role_key: Mapped[str] = mapped_column(String(40))
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"))
    job_id: Mapped[str | None] = mapped_column(ForeignKey("job_listings.id", ondelete="SET NULL"))
    difficulty: Mapped[int]
    duration_minutes: Mapped[int]
    status: Mapped[str] = mapped_column(String(12), default="active")
    started_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)
    finished_at: Mapped[datetime | None]
    overall_score: Mapped[int | None]
    report: Mapped[dict | None] = mapped_column(JSON)

    questions: Mapped[list["InterviewQuestion"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="InterviewQuestion.position"
    )


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True)
    position: Mapped[float]
    bank_key: Mapped[str] = mapped_column(String(60), default="")
    skill_key: Mapped[str] = mapped_column(String(40), default="")
    prompt: Mapped[str] = mapped_column(Text)
    origin: Mapped[str] = mapped_column(String(12), default="bank")
    is_follow_up: Mapped[bool] = mapped_column(default=False)
    # Rubric and model answer. Never sent to the client while the session is active.
    rubric: Mapped[dict] = mapped_column(JSON)
    # Public problem data for coding questions (statement, examples, starter code, visible tests).
    problem: Mapped[dict | None] = mapped_column(JSON)

    response: Mapped["InterviewResponse | None"] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, uselist=False
    )


class InterviewResponse(Base, CreatedAt):
    __tablename__ = "interview_responses"

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("interview_questions.id", ondelete="CASCADE"))
    answer: Mapped[str] = mapped_column(Text, default="")
    code: Mapped[str] = mapped_column(Text, default="")
    # Results from the browser sandbox. Reported by the client, so treated as practice data only.
    test_results: Mapped[dict | None] = mapped_column(JSON)
    skipped: Mapped[bool] = mapped_column(default=False)
    seconds_spent: Mapped[int] = mapped_column(default=0)

    evaluation: Mapped["InterviewEvaluation | None"] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, uselist=False
    )

    __table_args__ = (UniqueConstraint("question_id"),)


class InterviewEvaluation(Base, CreatedAt):
    __tablename__ = "interview_evaluations"

    id: Mapped[int] = mapped_column(primary_key=True)
    response_id: Mapped[int] = mapped_column(ForeignKey("interview_responses.id", ondelete="CASCADE"), unique=True)
    evaluator: Mapped[str] = mapped_column(String(80))
    score: Mapped[int]
    dimensions: Mapped[dict] = mapped_column(JSON)
    feedback: Mapped[dict] = mapped_column(JSON)
