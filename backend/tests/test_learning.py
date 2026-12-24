from datetime import date, datetime, timedelta

import pytest

from app.data.project_ideas import recommend_projects
from app.data.quizzes import QUIZZES
from app.data.skills import SKILL_BY_KEY
from app.db.models import PlannerTask
from app.modules.learning.assessments import level_from_result
from app.modules.learning.calendar import study_calendar
from app.modules.learning.curriculum import Signals, design_modules, lessons_for
from app.modules.learning.estimator import estimate, skill_hours
from app.modules.learning.gaps import missing_prerequisites
from app.modules.learning.planner import build_schedule, study_dates


def row(skill, level=0, needed=2, required=3, jobs=("Acme", "Bolt", "Core"), priority=1.0, head_start=""):
    return {
        "skill": skill, "name": SKILL_BY_KEY[skill].name, "level": level, "needed": needed, "required_count": required, "preferred_count": 0, "priority": priority,
        "why": "Needed.", "jobs": [{"id": j, "title": "x", "company": j} for j in jobs], "is_fundamental": SKILL_BY_KEY[skill].stage == 1, "from_baseline": False, "head_start": head_start,
    }


def report(missing=(), improve=(), jobs=3):
    return {"missing": list(missing), "improve": list(improve), "jobs": [{"id": i} for i in range(jobs)], "prerequisites": [], "practical": []}


def order(modules):
    return [m.skill for m in modules]


def test_prerequisites_come_first():
    modules = order(design_modules(report([row("kubernetes"), row("docker"), row("linux")]), {}, Signals()))
    assert modules.index("linux") < modules.index("docker") < modules.index("kubernetes")


def test_missing_foundation_is_added():
    modules = {m.skill: m for m in design_modules(report([row("fastapi")]), {}, Signals())}
    assert "python" in modules and "before FastAPI" in modules["python"].why


def test_known_foundation_is_not_added():
    assert "python" not in order(design_modules(report([row("fastapi")]), {"python": 2, "rest-api": 2, "networking": 1}, Signals()))


def test_no_module_precedes_the_phase_of_its_prerequisite():
    modules = design_modules(report([row(k) for k in ("rag", "mlops", "kubernetes", "react", "system-design")]), {}, Signals())
    phases = {m.skill: m.phase for m in modules}
    for m in modules:
        assert all(phases[p] <= m.phase for p in SKILL_BY_KEY[m.skill].needs if p in phases)


def test_single_employer_need_goes_on_the_company_track():
    modules = {m.skill: m for m in design_modules(report([row("sql"), row("graphql", required=1, jobs=("Bolt",))]), {}, Signals())}
    assert modules["sql"].track == "core" and modules["graphql"].track == "company" and modules["graphql"].companies == ["Bolt"]


def test_weak_result_moves_a_topic_up_and_adds_revision():
    modules = {m.skill: m for m in design_modules(report([row("docker", priority=0.2)]), {"sql": 2, "linux": 1}, Signals(weak={"sql": "Your last SQL check scored 40 percent"}))}
    assert modules["sql"].needs_revision and modules["sql"].priority > modules["docker"].priority
    assert lessons_for(modules["sql"])[0]["kind"] == "revise"


def test_repeated_failure_brings_back_the_foundation():
    signals = Signals(weak={"db-optimisation": "Low"}, repeated={"db-optimisation"})
    modules = {m.skill: m for m in design_modules(report(), {"sql": 2, "db-optimisation": 1}, signals)}
    assert "difficult twice" in modules["sql"].why


def test_plan_always_ends_with_interview_preparation():
    assert order(design_modules(report([row("sql")]), {}, Signals()))[-1] == "communication"


def test_prerequisite_report_is_transitive():
    found = {p["skill"] for p in missing_prerequisites(["kubernetes"], {})}
    assert found == {"docker", "linux"}


@pytest.mark.parametrize("right,expected", [((1, 1, 1, 1), 3), ((1, 1, 1, 0), 1), ((1, 1, 0, 0), 1), ((1, 0, 0, 0), 0)])
def test_level_shown_by_a_check(right, expected):
    answers = [{"correct": bool(r), "level": lvl} for r, lvl in zip(right, (1, 2, 2, 3), strict=True)]
    assert level_from_result(answers) == expected


def test_effort_adds_up_and_falls_with_skill():
    low, high = skill_hours("sql", 0, 2)
    assert (low, high) == (16.5, 30.8)  # 22 hours x 0.75 and x 1.4
    assert skill_hours("sql", 1, 2)[1] < high and skill_hours("sql", 2, 2) == (0.0, 0.0)
    result = estimate(report([row("sql"), row("docker")]) | {"practical": []}, "junior", 7)
    assert result["low"] == round(sum(t["low"] for t in result["tasks"])) and result["low"] < result["high"]
    assert result["weeks_low"] == -(-sum(t["low"] for t in result["tasks"]) // 7)
    assert any("not a prediction" in a for a in result["assumptions"])


def lesson(key, minutes, kind="learn"):
    return {"key": key, "title": key, "minutes": minutes, "skill": "sql", "name": "SQL", "kind": kind}


MONDAY = date(2027, 1, 4)


def test_schedule_respects_daily_time_days_and_blocks():
    dates = study_dates(MONDAY, [0, 2, 4], ["2027-01-06"], 14)
    assert [d.isoformat() for d in dates] == ["2027-01-04", "2027-01-08", "2027-01-11", "2027-01-13", "2027-01-15"]
    tasks = build_schedule([lesson("a", 200), lesson("b", 90)], dates, 75, None)
    per_day: dict = {}
    for t in tasks:
        per_day[t["day"]] = per_day.get(t["day"], 0) + t["minutes"]
        assert t["minutes"] <= 60
    assert set(per_day) <= set(dates) and max(per_day.values()) <= 75


def test_schedule_covers_every_minute_of_short_plans():
    tasks = build_schedule([lesson("a", 130), lesson("b", 45)], study_dates(MONDAY, list(range(7)), []), 120, None)
    for key, minutes in (("a", 130), ("b", 45)):
        assert sum(t["minutes"] for t in tasks if t["lesson_key"] == key) == minutes


def test_schedule_adds_weekly_revision_and_interview():
    tasks = build_schedule([lesson("a", 2000)], study_dates(MONDAY, list(range(7)), []), 90, 5)
    assert {t["day"].weekday() for t in tasks if t["kind"] == "revision"} == {5}
    assert len([t for t in tasks if t["kind"] == "interview"]) == 4


def test_huge_daily_time_is_limited():
    tasks = build_schedule([lesson("a", 5000)], [MONDAY], 480, None)
    assert sum(t["minutes"] for t in tasks) <= 360


def test_projects_close_gaps_and_skip_what_exists():
    ideas = recommend_projects("backend", ["docker", "auth"], ["sql"], [])
    assert ideas[0]["key"] == "booking-api" and "docker" in ideas[0]["closes"]
    again = recommend_projects("backend", ["docker", "auth"], ["sql"], [{"python", "fastapi", "sql", "rest-api", "auth", "testing", "docker", "db-optimisation"}])
    assert "booking-api" not in [i["key"] for i in again]
    assert recommend_projects("backend", [], [], []) == []


# --- Through the API ------------------------------------------------------------------------------------------


def answers_for(client, skill, right: int):
    check = client.get(f"/api/v1/assessments/{skill}").json()
    choices = {}
    for index, q in enumerate(check["questions"]):
        correct = QUIZZES[skill][q["id"]][2]
        choices[q["id"]] = correct if index < right else next(o for o in q["options"] if o != correct)
    return client.post(f"/api/v1/assessments/{skill}", json={"seed": check["seed"], "answers": choices}).json()


def test_check_never_sends_the_answer(member):
    check = member.get("/api/v1/assessments/sql").json()
    assert set(check["questions"][0]) == {"id", "question", "options"} and len(check["questions"]) == 6


def test_plan_comes_from_selected_jobs(synced, member):
    jobs = member.get("/api/v1/matches", params={"everywhere": True, "all_roles": True}).json()["items"]
    target = next(j["job"]["id"] for j in jobs if j["job"]["title"] == "Full-Stack Developer")
    member.put(f"/api/v1/saved/{target}", json={})
    plan = member.post("/api/v1/curriculum").json()
    skills = {m["skill"] for p in plan["phases"] for m in p["modules"]}
    assert plan["basis"]["kind"] == "selected" and {"react", "docker"} <= skills
    assert plan["current"]["lesson"]


def test_failed_check_changes_the_plan_and_progress_survives(member):
    first = member.post("/api/v1/curriculum").json()
    skill = first["current"]["skill"]
    member.put(f"/api/v1/lessons/{skill}/learn", json={"done": True, "notes": "kept"})
    result = answers_for(member, "sql", 0)
    assert result["score"] == 0 and result["plan_changed"] is True
    plan = member.get("/api/v1/curriculum").json()
    assert plan["version"] == first["version"] + 1 and plan["current"]["skill"] == "sql" and plan["current"]["lesson"]["kind"] == "revise"
    assert member.get(f"/api/v1/lessons/{skill}").json()["progress"][f"{skill}:learn"] == {"done": True, "notes": "kept", "link": ""}
    assert len(member.get("/api/v1/curriculum/history").json()) == 2


def test_passing_a_check_confirms_the_level_and_raises_the_match(synced, member):
    def score():
        return next(i["match"]["score"] for i in member.get("/api/v1/matches").json()["items"] if i["job"]["title"] == "Backend Engineer")

    before = score()
    result = answers_for(member, "sql", 6)
    assert result["passed"] and result["level"] == "Advanced"
    skill = next(s for s in member.get("/api/v1/profile").json()["skills"] if s["skill"] == "sql")
    assert skill["claimed"] == 2 and skill["assessed"] == 3 and skill["evidence"][0]["kind"] == "assessment"
    assert score() > before


def test_finishing_a_lesson_is_not_mastery(member):
    plan = member.post("/api/v1/curriculum").json()
    module = next(m for p in plan["phases"] for m in p["modules"] if m["has_check"])
    for item in module["lessons"]:
        if item["kind"] != "check":
            assert member.put(f"/api/v1/lessons/{module['skill']}/{item['kind']}", json={"done": True}).status_code == 200
    after = next(m for p in member.get("/api/v1/curriculum").json()["phases"] for m in p["modules"] if m["skill"] == module["skill"])
    assert after["status"] == "in_progress"


def test_same_gaps_do_not_create_a_new_version(member):
    assert member.post("/api/v1/curriculum").json()["version"] == member.post("/api/v1/curriculum").json()["version"] == 1


def test_missed_work_moves_forward_and_history_stays(db, member):
    from sqlalchemy import select, update

    from app.db.models import PlannerTask

    member.post("/api/v1/curriculum")
    tasks = member.get("/api/v1/planner", params={"days": 28}).json()["tasks"]
    assert tasks
    done = tasks[0]["id"]
    member.patch(f"/api/v1/planner/{done}", json={"status": "done"})
    db.execute(update(PlannerTask).where(PlannerTask.id != done).values(day=PlannerTask.day))
    late = db.scalars(select(PlannerTask).where(PlannerTask.status == "planned").order_by(PlannerTask.day).limit(3)).all()
    for task in late:
        task.day = task.first_planned_for = date.today() - timedelta(days=2)
    db.commit()
    assert member.get("/api/v1/planner").json()["missed"] == 3
    assert member.post("/api/v1/planner/rebuild").json()["scheduled"] > 0
    after = member.get("/api/v1/planner", params={"days": 28, "start": (date.today() - timedelta(days=3)).isoformat()}).json()
    assert after["missed"] == 0 and any(t["id"] == done and t["status"] == "done" for t in after["tasks"])
    assert any(t["moved"] for t in after["tasks"])


def test_plan_without_role_is_refused(client):
    from tests.conftest import sign_up

    sign_up(client)
    assert client.post("/api/v1/curriculum").status_code == 400


def test_a_second_check_brings_other_questions(member):
    first = {q["id"] for q in member.get("/api/v1/assessments/python").json()["questions"]}
    answers_for(member, "python", 0)
    last = {a["id"] for a in member.get("/api/v1/lessons/python").json()["attempts"][0].get("answers", [])} or None
    second = {q["id"] for q in member.get("/api/v1/assessments/python").json()["questions"]}
    assert first and second and (last is None or len(second & last) < 6)


def test_failing_a_check_does_not_add_the_skill(member):
    answers_for(member, "kubernetes", 0)
    assert "kubernetes" not in {s["skill"] for s in member.get("/api/v1/profile").json()["skills"]}


def test_the_right_answer_is_not_the_longest_more_often_than_by_chance():
    questions = [q for pool in QUIZZES.values() for q in pool]
    assert sum(len(q[2]) > max(map(len, q[3])) for q in questions) / len(questions) < 0.3
    assert all(len({q[2], *q[3]}) == 4 for q in questions)
    for topic, pool in QUIZZES.items():
        assert len({q[1] for q in pool}) == len(pool) >= 6, topic
        assert {q[0] for q in pool} == {1, 2, 3}, topic


def test_today_follows_the_persons_time_zone(member):
    """Kiritimati is a day ahead of Pago Pago for part of every day, and never on the same clock."""
    days = {zone: member.get("/api/v1/planner", headers={"X-Timezone": zone}).json()["today"] for zone in ("Pacific/Kiritimati", "Pacific/Pago_Pago")}
    assert days["Pacific/Kiritimati"] > days["Pacific/Pago_Pago"]
    assert member.get("/api/v1/planner", headers={"X-Timezone": "../../etc/passwd"}).status_code == 200


def test_the_plan_can_be_added_to_a_calendar(member):
    member.post("/api/v1/curriculum")
    member.post("/api/v1/planner/rebuild")
    planned = member.get("/api/v1/planner?days=42").json()["tasks"]
    response = member.get("/api/v1/planner/calendar.ics")
    lines = response.text.split("\r\n")
    assert response.headers["content-type"].startswith("text/calendar") and lines[0] == "BEGIN:VCALENDAR" and lines[-2] == "END:VCALENDAR"
    assert lines.count("BEGIN:VEVENT") == lines.count("END:VEVENT") >= len(planned) > 0
    assert all(len(line.encode()) <= 75 for line in lines)
    times = [line.split(":")[1] for line in lines if line.startswith(("DTSTART", "DTEND"))]
    assert times == sorted(times), "sessions of one day follow each other"


def test_calendar_text_is_escaped():
    task = PlannerTask(id="t1", day=date(2026, 12, 24), title="SQL; joins, and\nindexes " + "é" * 60, minutes=30)
    text = study_calendar([task], "morning", datetime(2026, 12, 24))
    assert "SQL\\; joins\\, and\\nindexes" in text and "DTSTART:20261224T080000" in text
    assert all(len(line.encode()) <= 75 for line in text.split("\r\n"))


def test_calendar_is_private(client):
    assert client.get("/api/v1/planner/calendar.ics").status_code == 401


@pytest.mark.parametrize("start", ["0001-01-01", "9999-12-31"])
def test_the_planner_survives_impossible_weeks(member, start):
    assert member.get("/api/v1/planner", params={"start": start, "days": 42}).status_code == 200
