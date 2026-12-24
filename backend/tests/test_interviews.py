import copy
import re

import pytest

from app.data.coding_problems import PROBLEMS
from app.data.interview_bank import ALL_QUESTIONS
from app.data.skills import SKILL_BY_KEY
from app.modules.interviews.evaluate import (
    as_written,
    evaluate_behavioural,
    evaluate_coding,
    evaluate_knowledge,
    mid_sentence,
)

API = "/api/v1/interviews"


def rubric(key):
    q = ALL_QUESTIONS[key]
    return {"points": [{"label": n, "pattern": p} for n, p in q.points], "traps": [{"pattern": p, "correction": c} for p, c in q.traps], "model": q.model}


def test_better_answers_score_higher():
    r = rubric("sql-joins")
    scores = [evaluate_knowledge(a, r)["score"] for a in ("", "idk", "An inner join only returns matching rows and a left join returns all rows from the left table.", r["model"])]
    assert scores == sorted(scores) and scores[0] == 0 and scores[1] < 10 and scores[-1] >= 75


def test_keyword_list_scores_below_an_explanation():
    r = rubric("sql-joins")
    assert evaluate_knowledge("inner left null match customers", r)["score"] < 45


def test_known_misconception_is_corrected():
    result = evaluate_knowledge("The p-value of 0.04 means a 96 percent chance the effect is real, so I would ship it because it is significant.", rubric("stats-abtest"))
    assert "not the probability" in result["feedback"]["incorrect"][0]


def test_star_answer_beats_a_vague_one():
    star = (
        "Last semester in my college project two of us disagreed about the database. My goal was to keep us on schedule. I asked him to explain his view, then I suggested "
        "we test both for one day. In the end we chose his option, finished 3 days early, and I learned that testing beats arguing."
    )
    good, vague = (evaluate_behavioural(a, {"points": [], "model": ""}) for a in (star, "We talked and it was fine."))
    assert good["score"] > 75 > 30 > vague["score"]
    assert any("Result" in m for m in vague["feedback"]["missing"])


def test_team_only_answer_is_asked_for_personal_part():
    answer = "We had a project where we needed to finish on time. We split the work and we met daily and we finished it and we were happy with what we did as a team overall."
    assert any("yourself" in i for i in evaluate_behavioural(answer, {"points": [], "model": ""})["feedback"]["improvements"])


def test_coding_uses_tests_and_complexity():
    r = {"time": PROBLEMS[0].time, "space": PROBLEMS[0].space, "model": ""}
    good = evaluate_coding("I use a dictionary, so it is O(n) time and O(n) space. I look for the missing value first.", "code", {"passed": 5, "total": 5}, r)
    unrun = evaluate_coding("", "def f(): return 1 + 2 + 3 + 4 + 5 + 6 + 7", None, r)
    assert good["dimensions"]["correctness"] == 100 and good["dimensions"]["efficiency"] == 100
    assert unrun["dimensions"]["correctness"] <= 25 and any("not run" in m for m in unrun["feedback"]["missing"])


def start(client, **body):
    response = client.post(API, json={"mode": "technical", "difficulty": 1, "duration": 15} | body)
    assert response.status_code == 201, response.text
    return response.json()


def answer(client, session, text, **extra):
    response = client.post(f"{API}/{session['id']}/answers", json={"question_id": session["current"], "answer": text} | extra)
    assert response.status_code == 200, response.text
    return response.json()


def run_through(client, session, text):
    while session["current"]:
        session = answer(client, session, text)
    return client.post(f"{API}/{session['id']}/finish").json()


def test_rubric_is_hidden_until_the_report(member):
    session = start(member)
    assert set(session["questions"][0]) == {"id", "prompt", "skill", "is_follow_up", "answered", "problem", "origin", "answer"}
    after = answer(member, session, "I am not sure about this one at all.")
    assert "score" not in after["questions"][0] and after["score"] is None
    assert member.get(f"{API}/{session['id']}/report").status_code == 409


def test_weak_answer_gets_one_follow_up_and_the_limit_holds(member):
    session = start(member, duration=30)
    asked = len(session["questions"])
    first = answer(member, session, "I do not really know much about it.")
    assert first["questions"][1]["is_follow_up"] and len(first["questions"]) == asked + 1
    while first["current"]:
        first = answer(member, first, "I do not really know much about it.")
    assert sum(q["is_follow_up"] for q in first["questions"]) == 2


def test_report_has_everything_and_keeps_history(member):
    first = run_through(member, start(member), "It depends on the case because of the trade-off, for example in my project I used it.")
    assert first["status"] == "completed"
    second = run_through(member, start(member), "I do not know this topic.")
    report = member.get(f"{API}/{second['id']}/report").json()
    assert report["previous"]["score"] == first["score"] and report["limits"]
    assert {"overall", "dimensions", "skills", "revise", "strengths", "improve"} <= set(report["report"])
    question = report["questions"][0]
    assert question["reviewed_by"] == "Built-in rubric" and question["feedback"]["example_answer"]
    assert len(member.get(API).json()) == 2


def test_repeated_weakness_reaches_the_learning_plan(member):
    member.post("/api/v1/curriculum")
    for _ in range(2):
        session = start(member, focus_skill="sql", duration=15)
        assert session["questions"][0]["skill"] == "SQL"
        done = run_through(member, session, "Sorry, I have no idea how that works.")
    plan = member.get("/api/v1/curriculum").json()
    sql = next(m for p in plan["phases"] for m in p["modules"] if m["skill"] == "sql")
    assert sql["status"] == "needs_revision" and "interview answers averaged" in sql["why"] and plan["version"] > 1
    assert done["status"] == "completed"
    assert member.get(f"{API}/setup").json()["suggested"]["focus_skill"] == "sql"


def test_job_requirements_choose_the_questions(synced, member):
    items = member.get("/api/v1/matches", params={"all_roles": True}).json()["items"]
    job = next(i["job"] for i in items if i["job"]["title"] == "Machine Learning Engineer")
    session = start(member, job_id=job["id"], difficulty=2, duration=15)
    assert {q["skill"] for q in session["questions"]} <= {"Python", "SQL", "PyTorch", "Machine learning", "Statistics", "Apache Spark", "MLOps"}
    assert session["company"]["name"] == "Meesho"


def test_interrupted_interview_can_be_resumed(member):
    session = answer(member, start(member), "First answer with a little detail in it.")
    resumed = member.get(f"{API}/{session['id']}").json()
    assert resumed["current"] == session["current"] and resumed["questions"][0]["answer"].startswith("First answer")
    assert member.get(f"{API}/setup").json()["active"]["id"] == session["id"]


def test_abandoned_interview_is_closed_after_a_day(db, member):
    from datetime import timedelta

    from app.db.base import utcnow
    from app.db.models import InterviewSession

    session = start(member)
    row = db.get(InterviewSession, session["id"])
    row.started_at = utcnow() - timedelta(hours=30)
    db.commit()
    assert member.get(f"{API}/setup").json()["active"] is None
    assert member.get(API).json()[0]["status"] == "abandoned"


def test_answering_twice_or_after_the_end_is_refused(member):
    session = start(member)
    body = {"question_id": session["current"], "answer": "An answer with some words."}
    assert member.post(f"{API}/{session['id']}/answers", json=body).status_code == 200
    assert member.post(f"{API}/{session['id']}/answers", json=body).status_code == 409
    member.post(f"{API}/{session['id']}/finish")
    body["question_id"] = session["questions"][1]["id"]
    assert member.post(f"{API}/{session['id']}/answers", json=body).status_code == 409


def test_empty_answer_must_be_skipped_on_purpose(member):
    session = start(member)
    url = f"{API}/{session['id']}/answers"
    assert member.post(url, json={"question_id": session["current"], "answer": "  "}).status_code == 422
    assert member.post(url, json={"question_id": session["current"], "skipped": True}).status_code == 200


def test_coding_session(member):
    session = start(member, mode="coding", duration=20)
    problem = session["questions"][0]["problem"]
    assert problem["starter"].startswith("def ") and problem["tests"] and "solution" not in str(session)
    session = answer(member, session, "O(n) time and O(n) space with a dictionary.", code="def f(): pass", tests_passed=99)
    done = member.post(f"{API}/{session['id']}/finish").json()
    report = member.get(f"{API}/{done['id']}/report").json()
    tests = report["questions"][0]["tests"]
    assert tests["passed"] == tests["total"] == len(problem["tests"])


def test_project_interview_needs_a_project_and_uses_it(member):
    assert member.post(API, json={"mode": "project"}).status_code == 400
    member.post("/api/v1/profile/projects", json={"title": "Bus Tracker", "skills": ["python"]})
    session = start(member, mode="project", duration=20)
    assert "Bus Tracker" in session["questions"][0]["prompt"] and session["questions"][0]["origin"] == "profile"


@pytest.mark.parametrize("mode,stage", [("behavioural", ""), ("behavioural", "managerial"), ("technical", "system-design")])
def test_other_stages_start(member, mode, stage):
    assert start(member, mode=mode, stage=stage, duration=20)["questions"]


def test_labels_keep_acronyms_inside_a_sentence():
    assert [mid_sentence(x) for x in ("INNER keeps only matches", "Constant time", "SQL joins")] == ["INNER keeps only matches", "constant time", "SQL joins"]


@pytest.mark.parametrize("problem", PROBLEMS, ids=lambda p: p.key)
def test_every_model_solution_passes_its_own_tests(problem):
    scope: dict = {}
    exec(problem.solution, scope)  # our own catalogue, never a visitor's code
    for given, expected in (*problem.examples, *problem.tests):
        assert scope[problem.function](*copy.deepcopy(given)) == expected
    assert problem.function in problem.starter and problem.skill in SKILL_BY_KEY
    explanation = problem.approach.lower()
    assert re.search(problem.time, explanation), "the model explanation names its own time cost"


def test_starters_do_not_pass_by_accident():
    for problem in PROBLEMS:
        scope: dict = {}
        exec(problem.starter, scope)
        assert any(scope[problem.function](*copy.deepcopy(given)) != expected for given, expected in problem.tests), problem.key


def _as_spoken(text: str) -> str:
    """What a speech recogniser would write: no punctuation, no capitals, "o n" for O(n)."""
    return re.sub(r"\s+", " ", re.sub(r"[(),;:\"`]|\.(?=\s|$)", " ", text)).lower().strip()


def test_a_spoken_answer_is_worth_as_much_as_the_written_one():
    for key, question in ALL_QUESTIONS.items():
        if question.points and question.model:
            rubric = {"points": [{"label": n, "pattern": p} for n, p in question.points], "traps": [{"pattern": p, "correction": c} for p, c in question.traps]}
            written, spoken = (evaluate_knowledge(text, rubric)["score"] for text in (question.model, _as_spoken(question.model)))
            assert written - spoken <= 5, key


@pytest.mark.parametrize("said,written", [("it is o of n", "o(n)"), ("big O of n log n time", "o(n log n)"), ("Oh of one", "o(1)"), ("o of n squared", "o(n^2)"), ("so one of them", "so one of them")])
def test_spoken_costs(said, written):
    assert written in as_written(said)
