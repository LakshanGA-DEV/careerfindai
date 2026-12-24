from dataclasses import replace

import pytest

from app.core.config import MatchWeights
from app.modules.matching.engine import (
    Candidate,
    Job,
    JobRequirement,
    effective_skills,
    match,
    relevant_years,
)

W = MatchWeights()


def person(skills=None, roles=("backend",), category="1-2", years=1.5, total=None, **extra) -> Candidate:
    rows = {k: v if isinstance(v, tuple) else (v, None, False) for k, v in (skills or {}).items()}
    return Candidate(list(roles), category, effective_skills(rows), years, years if total is None else total, **({"country": "IN", "work_countries": ["IN"]} | extra))


def job(required=("python", "sql"), preferred=(), role="backend", seniority="junior", **extra) -> Job:
    requirements = [JobRequirement(k, True) for k in required] + [JobRequirement(k, False) for k in preferred]
    return Job(role, seniority, requirements, **({"min_years": 1.0, "places": [("IN", "Bengaluru")]} | extra))


STRONG = {"python": 2, "sql": 2, "rest-api": 2, "git": 2}


def test_weighted_score_matches_a_hand_calculation():
    # technical 0.85, experience 1, role 1, evidence 0, preferences 1 (open in the person's country)
    result = match(job(), person(STRONG), W)
    assert result["score"] == round(100 * (0.40 * 0.85 + 0.25 * 1 + 0.15 * 1 + 0.10 * 0 + 0.10 * 1))
    assert result["readiness"] == "accessible"


def test_same_input_gives_same_output():
    assert match(job(), person(STRONG), W) == match(job(), person(STRONG), W)


def test_missing_dimension_rescales_the_rest():
    result = match(job(places=[]), person(STRONG), W)
    parts = {d["key"]: d for d in result["dimensions"]}
    assert parts["preferences"]["score"] is None
    assert sum(d["effective_weight"] for d in result["dimensions"]) == pytest.approx(100, abs=0.3)


def test_weights_must_add_up():
    with pytest.raises(ValueError):
        MatchWeights(technical=0.9)


def test_fresher_is_not_punished_for_lacking_employment():
    fresher = person({"python": (2, 2, True), "sql": (2, 2, True)}, category="fresher", years=0)
    result = match(job(seniority="intern", min_years=None), fresher, W)
    assert result["experience"]["score"] == 1.0 and result["readiness"] == "accessible"


def test_a_listing_silent_about_experience_is_never_accessible():
    fresher = person({"python": (3, 3, True), "sql": (3, 3, True)}, category="fresher", years=0)
    result = match(job(seniority="unstated", min_years=None), fresher, W)
    assert result["score"] >= 70 and result["readiness"] == "target" and "does not say how much experience" in result["readiness_reason"]


def test_unrelated_years_count_only_a_little():
    relevant = person(STRONG, years=3, total=3)
    unrelated = person(STRONG, years=0, total=3)
    assert relevant_years(relevant) == 3 and relevant_years(unrelated) == 0.75
    assert match(job(min_years=3, seniority="mid"), relevant, W)["score"] > match(job(min_years=3, seniority="mid"), unrelated, W)["score"]


def test_experience_kinds_are_weighted_and_capped():
    assert relevant_years(person(years=0, other_months={"internship": 12})) == 0.5
    assert relevant_years(person(years=0, other_months={"academic": 12})) == 0.2
    assert relevant_years(person(years=0, other_months={"freelance": 120})) == 1.5


def test_claimed_expert_is_capped_until_assessed():
    assert effective_skills({"python": (4, None, False)})["python"].level == 3
    assert effective_skills({"python": (4, 1, False)})["python"].level == 1
    assert effective_skills({"python": (2, 4, False)})["python"].level == 4


def test_assessed_skill_scores_higher_than_the_same_claim():
    claimed = match(job(), person({"python": 2, "sql": 2}), W)["score"]
    assessed = match(job(), person({"python": (2, 2, True), "sql": (2, 2, True)}), W)["score"]
    assert assessed > claimed


def test_one_alternative_is_enough():
    options = Job("backend", "junior", [JobRequirement(k, True, 1) for k in ("java", "go", "python")], min_years=1)
    result = match(options, person({"python": 2}), W)
    assert result["skills"]["coverage"] == 100 and len(result["skills"]["required"]) == 1


def test_framework_implies_its_language_and_related_skill_gives_partial_credit():
    skills = {r["skill"]: r for r in match(job(required=("python", "react", "postgresql")), person({"fastapi": 2, "vue": 2}), W)["skills"]["required"]}
    assert skills["python"]["status"] == "met" and skills["python"]["inferred_from"] == "FastAPI"
    assert skills["react"]["status"] == "related" and skills["postgresql"]["status"] == "missing"


def test_missing_preferred_skill_never_blocks():
    result = match(job(preferred=("kubernetes", "terraform")), person(STRONG), W)
    assert result["eligibility"] == "eligible" and result["readiness"] in ("accessible", "target")


def test_hard_requirement_is_separate_from_the_score():
    abroad = job(places=[("US", "New York")], sponsorship="not_offered")
    result = match(abroad, person(STRONG), W)
    assert result["eligibility"] == "blocked" and result["readiness"] == "reach" and result["score"] > 50


def test_unknown_sponsorship_is_reported_as_unknown():
    result = match(job(places=[("US", "New York")]), person(STRONG), W)
    assert result["eligibility"] == "check" and "does not say" in result["checks"][0]["detail"]


def test_large_experience_gap_is_flagged_not_hidden():
    result = match(job(min_years=8, seniority="senior"), person(STRONG), W)
    assert result["eligibility"] == "blocked" and any(c["check"] == "Experience" for c in result["checks"])


def test_category_depends_on_the_person_not_the_employer():
    vacancy = job(required=("python", "sql", "docker", "system-design"), min_years=3, seniority="mid")
    expert = person({k: (3, 3, True) for k in ("python", "sql", "docker", "system-design")}, years=5)
    beginner = person({"python": 1}, category="fresher", years=0)
    assert match(vacancy, expert, W)["readiness"] == "accessible" and match(vacancy, beginner, W)["readiness"] == "reach"


def test_target_sits_between():
    vacancy = job(required=("python", "sql", "docker", "kubernetes"), min_years=2, seniority="mid")
    assert match(vacancy, person(STRONG, years=1.5), W)["readiness"] == "target"


def test_listing_without_skills_is_low_confidence():
    result = match(job(required=()), person(STRONG), W)
    assert result["confidence"] == "low" and result["skills"]["coverage"] is None and result["readiness"] != "accessible"


def test_person_without_skills_or_role_gets_a_result():
    result = match(job(), Candidate([], "fresher", {}, 0, 0), W)
    assert 0 <= result["score"] <= 100


def test_remote_region_covers_the_country():
    assert match(job(places=[("*A", "")], arrangement="remote"), person(STRONG), W)["in_region"] is True
    assert match(job(places=[("*E", "")], arrangement="remote"), person(STRONG), W)["in_region"] is False


def test_preferences_move_the_score():
    hybrid = job(arrangement="hybrid")
    assert match(hybrid, person(STRONG, arrangements=["hybrid"]), W)["score"] > match(hybrid, person(STRONG, arrangements=["remote"]), W)["score"]


def test_more_skill_never_lowers_the_score():
    vacancy = job(required=("python", "sql", "docker"), preferred=("caching",))
    previous = 0
    for level in range(1, 5):
        base = person({k: (level, level, True) for k in ("python", "sql", "docker")})
        score = match(vacancy, base, W)["score"]
        assert score >= previous
        previous = score
    assert match(replace(vacancy), base, W)["score"] == previous
