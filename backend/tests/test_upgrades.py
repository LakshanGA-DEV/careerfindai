"""Bugs found in the second audit, and the features added with it."""

from datetime import date

import pytest

from app.data.quizzes import QUIZZES
from app.db.models import JobListing, JobSkillRequirement
from app.modules.jobs.extract import extract_pay, extract_seniority, extract_years
from app.modules.learning.gaps import collect_demand
from app.modules.matching.engine import SkillState
from app.modules.profiles.resume import analyse_resume, months_between
from evaluation.run import off_subject, paraphrased_answers, pay, places, resumes, titles


@pytest.mark.parametrize("measure", [titles, places, pay, resumes])
def test_labelled_examples_are_read_correctly(measure):
    result = measure()
    assert result["accuracy"] >= 0.95, result["mistakes"]


def test_good_answers_pass_and_answers_to_other_questions_do_not():
    result = paraphrased_answers()
    assert result["at_least_60"] >= result["answers"] - 1, result["scores"]
    assert off_subject()["below_50"] >= 0.97


def test_years_written_with_the_word_twice():
    assert extract_years("## Requirements\n- 3.5 years to 8 years of relevant experience") == (3.5, 8)


def test_level_of_unusual_titles():
    assert extract_seniority("Member of Technical Staff", None) == "unstated"
    assert extract_seniority("Graduate Engineer Trainee", None) == "junior"


def test_a_company_that_moves_money_does_not_state_a_salary():
    assert extract_pay("Our payroll product pays salaries worth $5M per year to 100 teams") is None


# --- One of several --------------------------------------------------------------------------------------------


def listing(*requirements, seniority="mid", title="Engineer"):
    job = JobListing(id=title, title=title, seniority=seniority)
    job.requirements = [JobSkillRequirement(skill_key=k, kind=kind, any_of_group=group, evidence="") for k, kind, group in requirements]
    return job


def test_java_go_or_python_asks_for_one_of_them():
    jobs = [listing(("java", "required", 1), ("go", "required", 1), ("python", "required", 1), ("sql", "required", None), title=str(n)) for n in range(3)]
    demand = collect_demand(jobs, ["backend"], {})
    asked = {k for k, d in demand.items() if d.required_in}
    assert asked == {"python", "sql"}  # Python belongs to the basics of the role
    assert demand["go"].instead_of == {"python"} and not demand["go"].required_in


def test_the_option_you_know_is_the_one_that_counts():
    jobs = [listing(("java", "required", 1), ("go", "required", 1), title=str(n)) for n in range(3)]
    demand = collect_demand(jobs, ["backend"], {"go": SkillState(1, 1, None, False)})
    assert demand["go"].required_in and not demand["java"].required_in


def test_one_senior_listing_does_not_raise_the_bar_for_the_closest_matches():
    jobs = [listing(("sql", "required", None), seniority=s, title=str(n)) for n, s in enumerate(("junior", "junior", "principal"))]
    assert collect_demand(jobs, [], {}, chosen=False)["sql"].needed == 1
    assert collect_demand(jobs, [], {}, chosen=True)["sql"].needed == 3


# --- Checks -----------------------------------------------------------------------------------------------------


def take(client, skill, right):
    check = client.get(f"/api/v1/assessments/{skill}").json()
    answers = {}
    for index, q in enumerate(check["questions"]):
        correct = QUIZZES[skill][q["id"]][2]
        answers[q["id"]] = correct if index < right else next(o for o in q["options"] if o != correct)
    return {"seed": check["seed"], "answers": answers}


def test_sending_a_check_twice_counts_once(member):
    body = take(member, "sql", 6)
    first = member.post("/api/v1/assessments/sql", json=body).json()
    second = member.post("/api/v1/assessments/sql", json=body).json()
    assert first["score"] == second["score"] == 100 and first["id"] == second["id"]
    assert len(member.get("/api/v1/progress").json()["assessments"]) == 1


def test_a_check_open_in_two_tabs_is_marked_against_its_own_questions(member):
    one, two = take(member, "python", 6), take(member, "python", 6)
    assert member.post("/api/v1/assessments/python", json=one).json()["score"] == 100
    assert member.post("/api/v1/assessments/python", json=two).json()["score"] == 100


def test_mistakes_stay_until_answered_right(member):
    member.post("/api/v1/assessments/git", json=take(member, "git", 4))
    wrong = member.get("/api/v1/mistakes").json()
    assert len(wrong) == 2 and all(m["name"] == "Git" and m["answer"] != m["chosen"] for m in wrong)
    for _ in range(4):
        member.post("/api/v1/assessments/git", json=take(member, "git", 6))
    assert member.get("/api/v1/mistakes").json() == []


def test_mistakes_are_private(member, other):
    member.post("/api/v1/assessments/git", json=take(member, "git", 0))
    assert other.get("/api/v1/mistakes").json() == []


# --- What if ----------------------------------------------------------------------------------------------------


def test_learning_a_missing_skill_raises_the_score_as_promised(synced, member):
    item = next(i for i in member.get("/api/v1/matches", params={"everywhere": True, "all_roles": True}).json()["items"] if i["match"]["missing"])
    path = f"/api/v1/jobs/{item['job']['id']}/match"
    before = member.get(path).json()
    assert before["boosts"]["skills"], before["match"]
    best = before["boosts"]["skills"][0]
    assert best["score"] == before["match"]["score"] + best["gain"]
    gains = [b["gain"] for b in before["boosts"]["skills"]]
    assert gains == sorted(gains, reverse=True) and min(gains) > 0
    if before["boosts"]["together"]:
        assert before["boosts"]["together"]["score"] >= best["score"]


def test_skill_impact_counts_real_changes(synced, member):
    result = member.get("/api/v1/skill-impact").json()
    assert result["considered"] > 0 and result["skills"]
    for row in result["skills"]:
        assert row["average_gain"] > 0 and row["moved"] <= row["jobs"] <= result["considered"]
        assert len(row["examples"]) == min(3, row["moved"])
    # A skill that opens nothing is never listed next to one that does, and the order does not depend on chance.
    moved = [row["moved"] for row in result["skills"]]
    assert moved == sorted(moved, reverse=True) and (all(moved) or not any(moved))
    assert member.get("/api/v1/skill-impact").json() == result


def test_market_counts_the_stored_listings(synced, client):
    report = client.get("/api/v1/market", params={"role": "backend"}).json()
    listed = client.get("/api/v1/jobs", params={"role": "backend"}).json()["total"]
    assert report["total"] == listed > 0 and sum(b["count"] for b in report["experience"]) == listed
    assert all(0 < s["share"] <= 100 and s["required"] <= s["count"] for s in report["skills"])
    assert client.get("/api/v1/market", params={"role": "wizard"}).status_code == 422


def test_market_of_an_empty_role_is_empty_not_broken(client):
    report = client.get("/api/v1/market", params={"role": "mobile", "country": "IS"}).json()
    assert report["total"] == 0 and report["skills"] == [] and report["pay"] == []


# --- Planner and resume -----------------------------------------------------------------------------------------


def test_finishing_every_session_finishes_the_lesson(member):
    member.post("/api/v1/curriculum")
    tasks = member.get("/api/v1/planner", params={"days": 42, "start": date.today().isoformat()}).json()["tasks"]
    title = next(t["title"] for t in tasks if t["kind"] == "learn").split(" (session")[0]
    mine = [t for t in tasks if t["title"].split(" (session")[0] == title]
    skill = mine[0]["skill"]
    for task in mine[:-1]:
        member.patch(f"/api/v1/planner/{task['id']}", json={"status": "done"})
    learn = f"{skill}:learn"
    if len(mine) > 1:
        assert not member.get(f"/api/v1/lessons/{skill}").json()["progress"].get(learn, {}).get("done")
    member.patch(f"/api/v1/planner/{mine[-1]['id']}", json={"status": "done"})
    assert member.get(f"/api/v1/lessons/{skill}").json()["progress"][learn]["done"]


def test_months_of_work():
    now = date(2026, 12, 28)
    assert months_between("Jan 2024", "Jun 2024", now) == 6
    assert months_between("Oct 2026", "Present", now) == 3
    assert months_between("2021", "2023", now) == 24
    assert months_between("Jun 2024", "Jan 2024", now) is None
    assert months_between("13/2024", "14/2024", now) is None


def test_dates_on_their_own_line_take_the_title_above():
    text = "Work Experience\nBackend Intern, Acme\nJan 2025 - Mar 2025\n- Wrote APIs in Python"
    period = analyse_resume(text)["periods"][0]
    assert (period["title"], period["organisation"]) == ("Backend Intern", "Acme") and period["kind"] == "internship" and period["months"] == 3


def test_confirmed_work_is_added_once_and_counts(db, member):
    from app.db.models import UploadedDocument, User

    user = db.query(User).one()
    db.add(UploadedDocument(id="d" * 32, user_id=user.id, filename="a.pdf", media_type="application/pdf", size_bytes=1, sha256="0" * 64, storage_key="0" * 32, status="read", text="", extraction={"skills": []}))
    db.commit()
    work = [{"kind": "professional", "title": "Developer", "organisation": "Acme", "months": 24}, {"kind": "internship", "title": "Intern", "months": 3}]
    for _ in range(2):
        response = member.post(f"/api/v1/profile/documents/{'d' * 32}/confirm", json={"skills": [], "experiences": work})
        assert response.status_code == 204, response.text
    profile = member.get("/api/v1/profile").json()
    assert len(profile["experiences"]) == 2 and profile["years_total"] == 2
