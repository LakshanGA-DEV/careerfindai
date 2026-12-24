"""Preparation effort built from individual activities with visible assumptions."""

import math

from app.data.skills import SKILL_BY_KEY

# Study time from zero to each level, as a share of the hours to reach a working level.
LEVEL_SHARE = {0: 0.0, 1: 0.35, 2: 1.0, 3: 2.2, 4: 4.0}
LOW, HIGH = 0.75, 1.4
PROJECT_HOURS = 18
INTERVIEW_HOURS = {"intern": 6, "junior": 8, "unstated": 10, "mid": 12, "senior": 16, "principal": 18}

ASSUMPTIONS = [
    "Hours per skill are planning assumptions for a newcomer, scaled by the level you have and the level needed.",
    f"The range runs from {round(LOW * 100)} to {round(HIGH * 100)} percent of the middle estimate because people learn at different speeds.",
    "A related skill you already know removes about a third of the time.",
    "This is preparation time, not a prediction of when you will get a job.",
]


def skill_hours(key: str, level: int, needed: int, head_start: bool = False) -> tuple[float, float]:
    share = max(0.0, LEVEL_SHARE[needed] - LEVEL_SHARE[level])
    middle = SKILL_BY_KEY[key].hours * share * (0.67 if head_start else 1.0)
    return round(middle * LOW, 1), round(middle * HIGH, 1)


def weekly_hours(minutes_per_day: int, study_days: list[int]) -> float:
    return round(minutes_per_day * len(study_days) / 60, 1)


def estimate(report: dict, seniority: str, hours_per_week: float, interviews_done: int = 0) -> dict:
    tasks = []
    for row in report["missing"] + report["improve"]:
        low, high = skill_hours(row["skill"], row["level"], row["needed"], bool(row["head_start"]))
        verb = "Strengthen" if row["level"] else "Learn"
        tasks.append({"kind": "skill", "skill": row["skill"], "task": f"{verb} {row['name']}", "low": low, "high": high})
    for item in report["prerequisites"]:
        low, high = skill_hours(item["skill"], 0, 1)
        tasks.append({"kind": "prerequisite", "skill": item["skill"], "task": f"{item['name']} basics, before {item['needed_for']}", "low": low, "high": high})
    if report["missing"] or report["practical"]:
        tasks.append({"kind": "project", "skill": "", "task": "Build one project that shows these skills", "low": PROJECT_HOURS * LOW, "high": PROJECT_HOURS * HIGH})
    interview = max(2, INTERVIEW_HOURS.get(seniority, 10) - interviews_done)
    tasks.append({"kind": "interview", "skill": "", "task": "Interview practice", "low": round(interview * LOW, 1), "high": round(interview * HIGH, 1)})
    low, high = sum(t["low"] for t in tasks), sum(t["high"] for t in tasks)
    return {
        "tasks": tasks,
        "low": round(low),
        "high": round(high),
        "hours_per_week": hours_per_week,
        "weeks_low": math.ceil(low / hours_per_week) if hours_per_week else None,
        "weeks_high": math.ceil(high / hours_per_week) if hours_per_week else None,
        "assumptions": ASSUMPTIONS,
    }
