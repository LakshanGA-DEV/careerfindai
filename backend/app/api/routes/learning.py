from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select

from app.api.deps import CurrentUser, Db, limit, owned, track
from app.core.clock import today
from app.data.lessons import LESSONS
from app.data.project_ideas import recommend_projects
from app.data.quizzes import QUIZZES
from app.data.roles import ROLE_BY_KEY
from app.data.skills import LEVELS, SKILL_BY_KEY
from app.db.base import utcnow
from app.db.models import (
    AssessmentAttempt,
    CandidatePreferences,
    CurriculumPlan,
    LearningResource,
    LessonProgress,
    PlannerTask,
    Project,
)
from app.llm.gateway import ModelGateway
from app.llm.prompts import EXPLAIN_TOPIC
from app.llm.schemas import LessonHelp
from app.modules.learning import estimator
from app.modules.learning.assessments import build_check, mark_check, open_mistakes
from app.modules.learning.calendar import study_calendar
from app.modules.learning.curriculum import PASS_SCORE, active_plan, adapt_plan, generate_plan, plan_view
from app.modules.learning.gaps import analyse
from app.modules.learning.planner import missed_tasks, rebuild_schedule
from app.modules.matching.service import load_candidate

router = APIRouter(tags=["learning"])


def _skill(key: str) -> str:
    if key not in SKILL_BY_KEY:
        raise HTTPException(404, "This topic was not found.")
    return key


@router.get("/skill-gaps")
def skill_gaps(db: Db, user: CurrentUser) -> dict:
    """What the jobs you are aiming at need, compared with what you have."""
    report = analyse(db, user.id)
    candidate = load_candidate(db, user.id)
    preferences = db.get(CandidatePreferences, user.id)
    role = candidate.roles[0] if candidate.roles else "software-engineer"
    owned_sets = [set(p.skills) for p in db.scalars(select(Project).where(Project.user_id == user.id))]
    gap_keys = [r["skill"] for r in report["missing"] + report["improve"]]
    ideas = recommend_projects(role, gap_keys, [p["skill"] for p in report["practical"]], owned_sets)
    names = lambda keys: [SKILL_BY_KEY[k].name for k in keys]  # noqa: E731
    return report | {
        "effort": estimator.estimate(report, "unstated", estimator.weekly_hours(preferences.minutes_per_day, preferences.study_days)),
        "transferable": [
            {"name": r["name"], "note": r["head_start"]} for r in report["missing"] if r["head_start"]
        ],
        "projects": [
            {k: i[k] for k in ("key", "title", "objective", "outcomes", "features", "architecture", "level", "hours", "proof")}
            | {"stack": names(i["skills"]), "closes": names(i["closes"]), "proves": names(i["proves"])}
            for i in ideas
        ],
    }


@router.get("/curriculum")
def read_plan(db: Db, user: CurrentUser) -> dict | None:
    plan = active_plan(db, user.id)
    return plan_view(db, user.id, plan) if plan else None


@router.post("/curriculum", status_code=201)
def create_plan(db: Db, user: CurrentUser) -> dict:
    """Build a plan from current gaps, or a new version when they have changed. Progress is kept."""
    try:
        plan = generate_plan(db, user.id, "Built from your current skill gaps." if active_plan(db, user.id) is None else "You asked for an update.")
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    track(db, user.id, "plan_generated")
    db.commit()
    rebuild_schedule(db, user.id, today())
    return plan_view(db, user.id, plan)


@router.get("/curriculum/history")
def plan_history(db: Db, user: CurrentUser) -> list[dict]:
    rows = db.scalars(select(CurriculumPlan).where(CurriculumPlan.user_id == user.id).order_by(CurriculumPlan.version.desc()).limit(20))
    return [{"version": p.version, "reason": p.reason, "created_at": p.created_at, "role": p.role_key, "active": p.active} for p in rows]


@router.get("/lessons/{skill}")
def read_lesson(skill: str, db: Db, user: CurrentUser) -> dict:
    key = _skill(skill)
    definition, content = SKILL_BY_KEY[key], LESSONS.get(key)
    resources = db.scalars(select(LearningResource).where(LearningResource.skill_key == key, LearningResource.active.is_(True)).order_by(LearningResource.id)).all()
    progress = {p.lesson_key: p for p in db.scalars(select(LessonProgress).where(LessonProgress.user_id == user.id, LessonProgress.lesson_key.startswith(f"{key}:", autoescape=True)))}
    attempts = db.scalars(select(AssessmentAttempt).where(AssessmentAttempt.user_id == user.id, AssessmentAttempt.skill_key == key).order_by(AssessmentAttempt.created_at.desc()).limit(10)).all()
    plan = active_plan(db, user.id)
    module = next((m for m in plan.modules if m.skill_key == key), None) if plan else None
    state = load_candidate(db, user.id).skills.get(key)
    return {
        "skill": key, "name": definition.name, "category": definition.category, "level": LEVELS[state.level] if state else LEVELS[0],
        "intro": content.intro if content else "", "objectives": content.objectives if content else [], "exercise": content.exercise if content else "",
        "project": content.project if content else "", "written": content is not None,
        "prerequisites": [{"skill": k, "name": SKILL_BY_KEY[k].name} for k in definition.needs],
        "resources": [
            {"title": r.title, "url": r.url, "publisher": r.publisher, "kind": r.kind, "checked_at": r.last_checked_at, "verified": r.last_check_status is not None and r.last_check_status < 400}
            for r in resources
        ],
        "lessons": [{"key": x.lesson_key, "kind": x.kind, "title": x.title, "minutes": x.minutes} for x in module.lessons] if module else [],
        "why": module.why if module else "", "in_plan": module is not None, "needs_revision": bool(module and module.needs_revision),
        "progress": {k: {"done": p.status == "done", "notes": p.notes, "link": p.link} for k, p in progress.items()},
        "has_check": key in QUIZZES, "pass_score": PASS_SCORE,
        "attempts": [{"id": a.id, "score": a.score, "at": a.created_at, "level": LEVELS[a.assessed_level]} for a in attempts],
        "mastery": "Score at least 80 percent in the check" + (" and finish the practice and project." if content and content.project else " and finish the practice.") if key in QUIZZES
        else "There is no check for this topic yet, so finishing it is recorded as completed, not mastered.",
        "helper_available": ModelGateway(db).enabled,
    }


class LessonUpdate(BaseModel):
    done: bool
    notes: str = Field(default="", max_length=4000)
    link: str = Field(default="", max_length=300)

    @field_validator("link")
    @classmethod
    def _link(cls, value: str) -> str:
        if value and not value.startswith(("https://", "http://")):
            raise ValueError("Enter a full link that starts with https://")
        return value


@router.put("/lessons/{skill}/{kind}")
def update_lesson(skill: str, kind: Literal["learn", "practise", "build", "revise"], body: LessonUpdate, db: Db, user: CurrentUser) -> dict:
    """Mark a learning step. This records activity. Only a knowledge check can show mastery."""
    key = f"{_skill(skill)}:{kind}"
    row = db.get(LessonProgress, (user.id, key)) or LessonProgress(user_id=user.id, lesson_key=key)
    newly_done = body.done and row.status != "done"
    row.status = "done" if body.done else "open"
    row.notes, row.link = body.notes, body.link
    row.completed_at = (row.completed_at or utcnow()) if body.done else None
    db.add(row)
    if newly_done:
        track(db, user.id, "lesson_completed")
        for task in db.scalars(select(PlannerTask).where(PlannerTask.user_id == user.id, PlannerTask.lesson_key == key, PlannerTask.status == "planned")):
            task.status, task.completed_at = "done", utcnow()
    db.commit()
    plan = active_plan(db, user.id)
    return {"plan": plan_view(db, user.id, plan) if plan else None}


class HelpBody(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@router.post("/lessons/{skill}/help", dependencies=[limit("lesson-help", 30, 3600)])
def lesson_help(skill: str, body: HelpBody, db: Db, user: CurrentUser) -> dict:
    """Personal explanation from the optional language model."""
    key = _skill(skill)
    gateway = ModelGateway(db)
    if not gateway.enabled:
        raise HTTPException(503, "Personal explanations need a language model, and none is configured on this server.")
    candidate = load_candidate(db, user.id)
    state = candidate.skills.get(key)
    outcome = gateway.run(
        EXPLAIN_TOPIC, LessonHelp, user.id, skill=SKILL_BY_KEY[key].name, level=LEVELS[state.level if state else 0],
        role=ROLE_BY_KEY[candidate.roles[0]].title if candidate.roles else "Software Engineer", question=body.question,
    )
    if outcome is None:
        raise HTTPException(503, "The explanation could not be created right now. The lesson and its official resource are still available.")
    answer, model = outcome
    return answer.model_dump() | {"model": model, "generated": True}


# --- Knowledge checks -----------------------------------------------------------------------------------------


class CheckAnswers(BaseModel):
    seed: str = Field(pattern=r"^[0-9a-f]{12}$")
    answers: dict[int, str] = Field(max_length=20)


def _has_check(skill: str) -> str:
    if _skill(skill) not in QUIZZES:
        raise HTTPException(404, "There is no knowledge check for this topic yet.")
    return skill


@router.get("/assessments/{skill}")
def read_check(skill: str, db: Db, user: CurrentUser) -> dict:
    return build_check(db, user.id, _has_check(skill))


@router.post("/assessments/{skill}", status_code=201, dependencies=[limit("check", 60, 3600)])
def submit_check(skill: str, body: CheckAnswers, db: Db, user: CurrentUser) -> dict:
    attempt = mark_check(db, user.id, _has_check(skill), body.seed, body.answers)
    track(db, user.id, "assessment_taken")
    db.commit()
    before = active_plan(db, user.id)
    name = SKILL_BY_KEY[skill].inline
    after = adapt_plan(db, user.id, f"Your {name} check scored {attempt.score} percent.")
    changed = bool(after and before and after.id != before.id)
    if changed:
        rebuild_schedule(db, user.id, today())
    return {
        "id": attempt.id, "score": attempt.score, "correct": attempt.correct, "total": attempt.total, "level": LEVELS[attempt.assessed_level],
        "passed": attempt.score >= PASS_SCORE, "answers": attempt.answers, "plan_changed": changed,
        "message": _check_message(attempt.score, skill, changed),
    }


@router.get("/mistakes")
def read_mistakes(db: Db, user: CurrentUser) -> list[dict]:
    """Questions you got wrong the last time you saw them, newest first."""
    return open_mistakes(db, user.id)


def _check_message(score: int, skill: str, changed: bool) -> str:
    if score >= PASS_SCORE:
        return f"Your {SKILL_BY_KEY[skill].inline} level is now confirmed by an assessment, and your job matches use it."
    if changed:
        return f"{SKILL_BY_KEY[skill].name} moved up your learning plan, with a revision step first."
    return "Read the explanations below, practise a little and try again when you are ready."


# --- Planner --------------------------------------------------------------------------------------------------


def _task_out(task: PlannerTask) -> dict:
    return {
        "id": task.id, "day": task.day, "kind": task.kind, "title": task.title, "minutes": task.minutes, "skill": task.skill_key,
        "status": task.status, "moved": task.first_planned_for < task.day and task.status == "planned",
    }


@router.get("/planner")
def read_planner(db: Db, user: CurrentUser, start: date | None = None, days: Annotated[int, Query(ge=1, le=42)] = 7) -> dict:
    now = today()
    first = min(max(start, now - timedelta(days=3660)), now + timedelta(days=3660)) if start else now - timedelta(days=now.weekday())
    tasks = db.scalars(select(PlannerTask).where(PlannerTask.user_id == user.id, PlannerTask.day >= first, PlannerTask.day < first + timedelta(days=days)).order_by(PlannerTask.day, PlannerTask.position)).all()
    preferences = db.get(CandidatePreferences, user.id)
    plan = active_plan(db, user.id)
    view = plan_view(db, user.id, plan) if plan else None
    weekly = estimator.weekly_hours(preferences.minutes_per_day, preferences.study_days)
    weeks_left = None
    if preferences.target_date:
        weeks_left = round((preferences.target_date - now).days / 7, 1)
    return {
        "today": now, "start": first, "days": days, "tasks": [_task_out(t) for t in tasks], "missed": missed_tasks(db, user.id, now), "has_plan": plan is not None,
        "minutes_per_day": preferences.minutes_per_day, "study_days": preferences.study_days, "hours_per_week": weekly, "preferred_time": preferences.preferred_time,
        "target_date": preferences.target_date, "weeks_left": weeks_left,
        "target_note": _target_note(view, weekly, weeks_left),
        "milestones": [{"name": p["name"], "status": p["status"], "modules": [m["name"] for m in p["modules"]]} for p in view["phases"]] if view else [],
    }


@router.get("/planner/calendar.ics", response_class=Response)
def planner_calendar(db: Db, user: CurrentUser) -> Response:
    """Every planned session from today on, for the person's own calendar. Importing it again updates the same entries."""
    tasks = db.scalars(select(PlannerTask).where(PlannerTask.user_id == user.id, PlannerTask.day >= today(), PlannerTask.status == "planned").order_by(PlannerTask.day, PlannerTask.position)).all()
    content = study_calendar(tasks, db.get(CandidatePreferences, user.id).preferred_time, utcnow())
    return Response(content, media_type="text/calendar; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="careerforge-study-plan.ics"'})


def _target_note(view: dict | None, weekly: float, weeks_left: float | None) -> str:
    if not view or weeks_left is None or not weekly:
        return ""
    remaining = view["hours_low"] * (1 - view["progress"] / 100)
    if weeks_left <= 0:
        return "Your target date has passed. Choose a new one in Settings."
    if remaining > weekly * weeks_left:
        return f"The remaining plan needs about {round(remaining)} hours at least, and you have {round(weekly * weeks_left)} before your target date. Focus on the first phases or adjust the date."
    return "Your study time is enough for the lower estimate before your target date."


@router.post("/planner/rebuild")
def rebuild_planner(db: Db, user: CurrentUser) -> dict:
    """Schedule everything unfinished from today. Completed tasks stay where they are."""
    if active_plan(db, user.id) is None:
        raise HTTPException(400, "Create a learning plan first.")
    return {"scheduled": rebuild_schedule(db, user.id, today())}


def _finish_lesson(db: Db, user_id: str, task: PlannerTask) -> None:
    """The last planned session of a lesson completes it, so the plan and the planner tell the same story."""
    if not task.lesson_key or task.lesson_key.endswith(":check"):
        return
    db.flush()
    plan = active_plan(db, user_id)
    lesson = next((item for m in plan.modules for item in m.lessons if item.lesson_key == task.lesson_key), None) if plan else None
    done = db.scalar(select(func.sum(PlannerTask.minutes)).where(PlannerTask.user_id == user_id, PlannerTask.lesson_key == task.lesson_key, PlannerTask.status == "done")) or 0
    if lesson is None or done < lesson.minutes:
        return
    row = db.get(LessonProgress, (user_id, task.lesson_key)) or LessonProgress(user_id=user_id, lesson_key=task.lesson_key, notes="", link="")
    if row.status != "done":
        row.status, row.completed_at = "done", utcnow()
        db.add(row)
        track(db, user_id, "lesson_completed")


class TaskUpdate(BaseModel):
    status: Literal["planned", "done", "skipped"] | None = None
    day: date | None = None


@router.patch("/planner/{task_id}")
def update_task(task_id: str, body: TaskUpdate, db: Db, user: CurrentUser) -> dict:
    task = owned(db.get(PlannerTask, task_id), user)
    if body.day is not None:
        if body.day < today():
            raise HTTPException(400, "Choose today or a later day.")
        if body.day > today() + timedelta(days=730):
            raise HTTPException(400, "Choose a day within the next two years.")
        if task.status == "done":
            raise HTTPException(400, "Finished tasks stay on the day you did them.")
        task.day = body.day
    if body.status is not None:
        task.status = body.status
        task.completed_at = utcnow() if body.status == "done" else None
        if body.status == "done":
            _finish_lesson(db, user.id, task)
    db.commit()
    return _task_out(task)
