from datetime import date, datetime

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAt, new_id


class CurriculumPlan(Base, CreatedAt):
    """A version of the learning plan. Older versions stay readable; progress lives in LessonProgress."""

    __tablename__ = "curriculum_plans"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    version: Mapped[int]
    role_key: Mapped[str] = mapped_column(String(40))
    active: Mapped[bool] = mapped_column(default=True)
    reason: Mapped[str] = mapped_column(String(300))
    basis: Mapped[dict] = mapped_column(JSON, default=dict)

    modules: Mapped[list["CurriculumModule"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="CurriculumModule.position"
    )

    __table_args__ = (UniqueConstraint("user_id", "version"),)


class CurriculumModule(Base):
    __tablename__ = "curriculum_modules"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[str] = mapped_column(ForeignKey("curriculum_plans.id", ondelete="CASCADE"), index=True)
    position: Mapped[int]
    phase: Mapped[int]
    skill_key: Mapped[str] = mapped_column(ForeignKey("skills.key"))
    track: Mapped[str] = mapped_column(String(10))
    priority: Mapped[float]
    target_level: Mapped[int]
    hours_low: Mapped[float]
    hours_high: Mapped[float]
    why: Mapped[str] = mapped_column(Text)
    companies: Mapped[list] = mapped_column(JSON, default=list)
    needs_revision: Mapped[bool] = mapped_column(default=False)

    lessons: Mapped[list["Lesson"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="Lesson.position"
    )


class Lesson(Base):
    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(primary_key=True)
    module_id: Mapped[int] = mapped_column(ForeignKey("curriculum_modules.id", ondelete="CASCADE"), index=True)
    position: Mapped[int]
    # Stable across plan versions, e.g. "sql:practise", so regenerating a plan never loses progress.
    lesson_key: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(12))
    title: Mapped[str] = mapped_column(String(200))
    minutes: Mapped[int]


class LessonProgress(Base):
    __tablename__ = "lesson_progress"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    lesson_key: Mapped[str] = mapped_column(String(80), primary_key=True)
    status: Mapped[str] = mapped_column(String(12))
    notes: Mapped[str] = mapped_column(Text, default="")
    link: Mapped[str] = mapped_column(String(300), default="")
    completed_at: Mapped[datetime | None]


class AssessmentAttempt(Base, CreatedAt):
    __tablename__ = "assessment_attempts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    skill_key: Mapped[str] = mapped_column(ForeignKey("skills.key"))
    score: Mapped[int]
    correct: Mapped[int]
    total: Mapped[int]
    assessed_level: Mapped[int]
    answers: Mapped[list] = mapped_column(JSON)

    __table_args__ = (
        Index("ix_assessment_attempts_user_skill", "user_id", "skill_key", "created_at"),
        CheckConstraint("score between 0 and 100", name="score_range"),
    )


class PlannerTask(Base, CreatedAt):
    __tablename__ = "planner_tasks"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    day: Mapped[date]
    position: Mapped[int] = mapped_column(default=0)
    kind: Mapped[str] = mapped_column(String(12))
    title: Mapped[str] = mapped_column(String(200))
    minutes: Mapped[int]
    skill_key: Mapped[str] = mapped_column(String(40), default="")
    lesson_key: Mapped[str] = mapped_column(String(80), default="")
    status: Mapped[str] = mapped_column(String(10), default="planned")
    first_planned_for: Mapped[date]
    completed_at: Mapped[datetime | None]

    __table_args__ = (Index("ix_planner_tasks_user_day", "user_id", "day"),)
