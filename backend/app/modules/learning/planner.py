"""Turns the learning plan into realistic daily tasks and moves missed work forward."""

import math
from datetime import date, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db.models import CandidatePreferences, PlannerTask
from app.modules.learning.curriculum import active_plan, plan_view

HORIZON_DAYS = 28
MAX_BLOCK = 60
MIN_BLOCK = 15
MAX_DAILY_MINUTES = 360


def study_dates(start: date, days: list[int], blocked: list[str], horizon: int = HORIZON_DAYS) -> list[date]:
    closed = set(blocked)
    return [d for d in (start + timedelta(days=i) for i in range(horizon)) if d.weekday() in days and d.isoformat() not in closed]


def build_schedule(lessons: list[dict], dates: list[date], minutes_per_day: int, revision_day: int | None) -> list[dict]:
    """Fill each study day up to the daily limit. Pure function.

    lessons: ordered {key, title, minutes, skill, name, kind} still to be done.
    """
    budget = min(minutes_per_day, MAX_DAILY_MINUTES)
    queue = [dict(item, left=item["minutes"], part=0, parts=math.ceil(item["minutes"] / MAX_BLOCK)) for item in lessons]
    tasks: list[dict] = []
    recent: list[str] = []
    weeks_with_interview: set[tuple[int, int]] = set()
    for day in dates:
        free, position = budget, 0

        def place(kind: str, title: str, minutes: int, skill: str = "", key: str = "", day: date = day) -> None:
            nonlocal free, position
            tasks.append({"day": day, "position": position, "kind": kind, "title": title, "minutes": minutes, "skill": skill, "lesson_key": key})
            free -= minutes
            position += 1

        if day.weekday() == revision_day and recent:
            place("revision", f"Revise this week: {', '.join(dict.fromkeys(recent[-3:]))}", min(30, budget))
            recent.clear()
        week = day.isocalendar()[:2]
        last_day_of_week = not any(d.isocalendar()[:2] == week and d > day for d in dates)
        if last_day_of_week and week not in weeks_with_interview and free >= MIN_BLOCK:
            place("interview", "Practice interview and review the feedback", min(30, free))
            weeks_with_interview.add(week)
        while queue and free >= MIN_BLOCK:
            item = queue[0]
            block = min(item["left"], free, MAX_BLOCK)
            if item["left"] - block and item["left"] - block < MIN_BLOCK and free >= item["left"]:
                block = item["left"]
            item["part"] += 1
            split = item["minutes"] > block or item["part"] > 1
            title = f"{item['title']} (session {item['part']})" if split else item["title"]
            kind = {"check": "assessment", "build": "project", "practise": "practice"}.get(item["kind"], "learn")
            place(kind, title, block, item["skill"], item["key"])
            recent.append(item["name"])
            item["left"] -= block
            if item["left"] <= 0:
                queue.pop(0)
    return tasks


def rebuild_schedule(db: Session, user_id: str, today: date) -> int:
    """Replace unfinished tasks. Completed and skipped tasks stay as history."""
    preferences = db.get(CandidatePreferences, user_id)
    plan = active_plan(db, user_id)
    if preferences is None or plan is None:
        return 0
    view = plan_view(db, user_id, plan)
    started = dict(
        db.execute(
            select(PlannerTask.lesson_key, func.sum(PlannerTask.minutes))
            .where(PlannerTask.user_id == user_id, PlannerTask.status == "done", PlannerTask.lesson_key != "")
            .group_by(PlannerTask.lesson_key)
        ).all()
    )
    lessons = []
    for phase in view["phases"]:
        for module in phase["modules"]:
            for lesson in module["lessons"]:
                left = lesson["minutes"] - int(started.get(lesson["key"], 0) or 0)
                if not lesson["done"] and left > 0:
                    lessons.append(lesson | {"minutes": left, "skill": module["skill"], "name": module["name"]})
    original = {
        (t.lesson_key, t.title): t.first_planned_for
        for t in db.scalars(select(PlannerTask).where(PlannerTask.user_id == user_id, PlannerTask.status == "planned"))
    }
    db.execute(delete(PlannerTask).where(PlannerTask.user_id == user_id, PlannerTask.status == "planned"))
    done_today = {t.kind for t in db.scalars(select(PlannerTask).where(PlannerTask.user_id == user_id, PlannerTask.day == today, PlannerTask.status == "done"))}
    start = today + timedelta(days=1) if done_today else today
    dates = study_dates(start, preferences.study_days, preferences.blocked_dates)
    tasks = build_schedule(lessons, dates, preferences.minutes_per_day, preferences.revision_day)
    for task in tasks:
        planned = original.get((task["lesson_key"], task["title"]), task["day"])
        db.add(
            PlannerTask(
                user_id=user_id, day=task["day"], position=task["position"], kind=task["kind"], title=task["title"][:200], minutes=task["minutes"],
                skill_key=task["skill"], lesson_key=task["lesson_key"], first_planned_for=min(planned, task["day"]),
            )
        )
    db.commit()
    return len(tasks)


def missed_tasks(db: Session, user_id: str, today: date) -> int:
    return db.scalar(select(func.count()).select_from(PlannerTask).where(PlannerTask.user_id == user_id, PlannerTask.status == "planned", PlannerTask.day < today)) or 0


