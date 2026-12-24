import pytest

from app.data.interview_bank import SYSTEM_DESIGN, TECHNICAL
from app.data.places import covers
from app.data.roles import classify_role
from app.data.skills import SKILLS
from app.modules.interviews.evaluate import evaluate_knowledge
from app.modules.jobs.extract import (
    extract_authorisation,
    extract_facts,
    extract_pay,
    extract_requirements,
    extract_seniority,
    extract_years,
)
from app.modules.jobs.places import parse_places
from app.modules.jobs.skill_text import find_skills, resolve_skill
from app.modules.jobs.text import html_to_text, plain_to_text


@pytest.mark.parametrize("typed,key", [("React.js", "react"), ("ReactJS", "react"), ("react", "react"), ("Postgres", "postgresql"), ("k8s", "kubernetes"), ("Golang", "go"), ("C++", "cpp"), ("Node.js", "nodejs"), ("Google Cloud Platform", "gcp")])
def test_aliases_map_to_one_skill(typed, key):
    assert resolve_skill(typed) == key


def test_unknown_skill_is_not_guessed():
    assert resolve_skill("Underwater basket weaving") is None


@pytest.mark.parametrize(
    "text,absent",
    [
        ("You will go above and beyond. Go to market with us.", "go"),
        ("You excel in teams and express ideas swiftly.", "excel"),
        ("JavaScript only", "java"),
        ("Join our R&D department", "r"),
        ("We spark joy every spring", "spark"),
        ("A scalable platform", "scala"),
        ("The rest of the team", "rest-api"),
    ],
)
def test_ordinary_words_are_not_skills(text, absent):
    assert absent not in find_skills(text)


def test_catalogue_has_no_missing_or_circular_prerequisites():
    needs = {s.key: s.needs for s in SKILLS}
    done: set[str] = set()

    def visit(key, path=()):
        assert key in needs and key not in path, (key, path)
        if key not in done:
            for parent in needs[key]:
                visit(parent, (*path, key))
            done.add(key)

    for key in needs:
        visit(key)


JD = html_to_text(
    "<h3>About us</h3><p>Our 20 years in Java consulting.</p><h3>What you will do</h3><ul><li>Run Kafka in production</li></ul>"
    "<h3>Requirements</h3><ul><li>3-5 years of experience in software development</li><li>Python and SQL</li><li>One of Java, Go or Rust</li><li>Docker is a plus</li></ul>"
    "<h3>Nice to have</h3><ul><li>Kubernetes</li></ul><h3>Benefits</h3><p>Excel courses</p>"
)


def test_required_and_preferred_stay_separate():
    found = {r.skill_key: r for r in extract_requirements(JD)}
    assert {k for k, r in found.items() if r.kind == "required"} == {"python", "sql", "java", "go", "rust"}
    assert {k for k, r in found.items() if r.kind == "preferred"} == {"docker", "kubernetes", "message-queues"}
    assert "excel" not in found


def test_alternatives_share_a_group():
    found = {r.skill_key: r.any_of_group for r in extract_requirements(JD)}
    assert found["java"] == found["go"] == found["rust"] is not None
    assert found["python"] is None


def test_long_language_list_is_not_a_demand_for_all():
    requirements = extract_requirements("## Requirements\n- We work mostly in Java, Ruby, Scala and Go")
    assert len({r.any_of_group for r in requirements}) == 1 and requirements[0].any_of_group


@pytest.mark.parametrize(
    "text,expected",
    [
        ("## Requirements\n- 3-5 years of experience in software", (3, 5)),
        ("## Requirements\n- 5+ years of industry experience\n- 2+ years of experience with Go", (5, None)),
        ("## Requirements\n- Three or more years building web apps", (3, None)),
        ("## About us\n- 25 years of experience in banking", (None, None)),
        ("## Requirements\n- Python", (None, None)),
        ("## Nice to have\n- 8+ years of experience", (None, None)),
    ],
)
def test_years(text, expected):
    assert extract_years(text) == expected


def test_years_in_the_title_are_read_when_the_text_has_none():
    assert extract_facts("Python", "Analyst - Exp 4-6 years").min_years == 4


@pytest.mark.parametrize("title,years,level", [("Software Engineering Intern", None, "intern"), ("Junior Developer", None, "junior"), ("SDE 2", None, "mid"), ("Engineer 3", 3, "mid"), ("Senior Data Engineer", 5, "senior"), ("Staff Engineer", None, "principal"), ("Developer", 1, "junior"), ("Developer", None, "unstated")])
def test_seniority(title, years, level):
    assert extract_seniority(title, years) == level


@pytest.mark.parametrize(
    "text,status",
    [
        ("We are unable to sponsor visas.", "not_offered"),
        ("Visa sponsorship is not available.", "not_offered"),
        ("We can sponsor work visas for this role.", "offered"),
        ("Must be a US citizen.", "citizens_only"),
        ("You must be authorized to work in Ireland.", None),
        ("Great team.", None),
        ("We hire regardless of race, religion, citizenship or disability.", None),
    ],
)
def test_sponsorship_is_reported_only_when_stated(text, status):
    assert extract_authorisation(text)[0] == status


def test_equal_opportunity_text_is_not_a_work_authorisation_rule():
    policy = "All decisions are based solely on merit, regardless of race, color, sex, national origin, citizenship or age."
    assert extract_authorisation(policy) == (None, "")
    assert extract_authorisation(policy + "\nYou must have the right to work in India.")[1] == "You must have the right to work in India"


def test_pay_needs_currency_and_context():
    pay = extract_pay("The annual base salary range is $180,000 - $240,000.")
    assert (pay.low, pay.high, pay.currency, pay.period, pay.kind) == (180000, 240000, "USD", "year", "base")
    lakhs = extract_pay("Compensation: ₹12-18 LPA")
    assert (lakhs.low, lakhs.high, lakhs.currency, lakhs.period) == (1200000, 1800000, "INR", "year")
    assert extract_pay("We serve 100,000 - 200,000 users with great pay.") is None
    assert extract_pay("Raised $10 - $20 million") is None


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Bangalore, Karnataka", [("IN", "Bengaluru")]),
        ("Remote, Canada; Remote, United States", [("CA", ""), ("US", "")]),
        ("San Francisco, NYC", [("US", "San Francisco"), ("US", "New York")]),
        ("Remote, APAC", [("*A", "")]),
        ("N/A", []),
    ],
)
def test_places(text, expected):
    assert parse_places(text) == expected


@pytest.mark.parametrize(
    "title,role",
    [("Senior Backend Engineer, AI Platform", "backend"), ("Machine Learning Engineer", "ml-engineer"), ("Account Executive, Data", None), ("Engineering Manager", None), ("Data Analyst", "data-analyst"), ("SDET", "qa"), ("Site Reliability Engineer", "devops"), ("Product Manager", None), ("Software Development Engineer 2", "software-engineer")],
)
def test_role_classification(title, role):
    assert classify_role(title) == role


def test_provider_markup_becomes_plain_text():
    text = html_to_text('<p>Hi <script>alert(1)</script><img src=x onerror=alert(2)></p><ul><li><p>One</p></li></ul><p><strong>Skills</strong></p>')
    assert text == "Hi\n- One\n## Skills"
    assert html_to_text("&lt;h2&gt;Role&lt;/h2&gt;&lt;p&gt;Build&lt;/p&gt;") == "## Role\nBuild"
    assert plain_to_text("WHAT YOU NEED\n• Python\nplain") == "## WHAT YOU NEED\n- Python\nplain"


def test_every_model_answer_satisfies_its_own_rubric():
    for q in (*TECHNICAL, *SYSTEM_DESIGN):
        rubric = {"points": [{"label": label, "pattern": p} for label, p in q.points], "traps": [{"pattern": p, "correction": c} for p, c in q.traps], "model": q.model}
        result = evaluate_knowledge(q.model, rubric)
        assert result["feedback"]["missing"] == [] and result["feedback"]["incorrect"] == [], q.key


@pytest.mark.parametrize("text,code", [("Belgrade, Serbia", "RS"), ("Budapest, Hungary", "HU"), ("Remote - Peru", "PE"), ("Istanbul, Turkey", "TR"), ("Atlanta, Georgia", "US")])
def test_less_common_countries_are_known(text, code):
    assert [c for c, _ in parse_places(text)] == [code]


def test_remote_regions_include_the_newer_countries():
    assert covers("*M", "PE") and covers("*A", "KH") and covers("*E", "RS")
    assert not covers("*E", "PE") and not covers("*E", "MM") and not covers("*A", "RS")


def test_a_listing_written_in_lower_case():
    """Seen on a real board: no capitals at all, so sentences and names are only recognisable by their words."""
    text = "## you should apply if you\nhave 1–2 years of experience in data science or a related role. have strong sql skills, e.g. joins. have hands-on python experience. know docker, ci/cd etc. and aws ec2."
    found = {r.skill_key: r for r in extract_requirements(text)}
    assert {"sql", "python", "docker", "cicd", "aws"} <= found.keys()
    assert all(r.kind == "required" and r.any_of_group is None for r in found.values())
    assert found["sql"].evidence == "have strong sql skills, e.g. joins"


def test_github_actions_is_not_git():
    assert set(find_skills("GitHub Actions pipelines")) == {"cicd"}
    assert "git" in find_skills("your GitHub profile")


def test_an_object_oriented_language_is_about_the_language():
    assert "oop" not in find_skills("Proficiency in one or more object-oriented programming languages like Java, C/C++, Scala, Python")
    assert "oop" in find_skills("Strong object-oriented programming and design skills")
