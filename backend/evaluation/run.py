"""Prints measured quality of the rule-based extraction and answer review.

    python -m evaluation.run
"""

from app.data.interview_bank import ALL_QUESTIONS, SYSTEM_DESIGN, TECHNICAL
from app.data.roles import classify_role
from app.data.skills import SKILL_BY_KEY
from app.modules.interviews.evaluate import evaluate_knowledge
from app.modules.interviews.service import _rubric
from app.modules.jobs.extract import extract_pay, extract_requirements, extract_seniority, extract_years
from app.modules.jobs.places import parse_places
from app.modules.profiles.resume import analyse_resume
from evaluation.datasets import ANSWERS, JOB_TEXTS, WEAK_IN_DISGUISE, YEAR_TEXTS
from evaluation.datasets_more import PARAPHRASED, PAY_TEXTS, PLACE_TEXTS, RESUMES, TITLES, UNSEEN


def skill_extraction() -> dict:
    hits = found_total = wanted_total = kind_right = 0
    mistakes = []
    for text, required, preferred in JOB_TEXTS:
        found = {r.skill_key: r.kind for r in extract_requirements(text)}
        wanted = dict.fromkeys(required, "required") | dict.fromkeys(preferred, "preferred")
        common = found.keys() & wanted.keys()
        hits += len(common)
        found_total += len(found)
        wanted_total += len(wanted)
        kind_right += sum(found[k] == wanted[k] for k in common)
        if found.keys() != wanted.keys():
            mistakes.append({"text": text.replace("\n", " ")[:70], "missed": sorted(wanted.keys() - found.keys()), "extra": sorted(found.keys() - wanted.keys())})
    return {
        "texts": len(JOB_TEXTS), "labels": wanted_total, "precision": round(hits / found_total, 3), "recall": round(hits / wanted_total, 3),
        "required_or_preferred_accuracy": round(kind_right / hits, 3), "mistakes": mistakes,
    }


def years_reading() -> dict:
    mistakes = [(text, (low, high), extract_years(text)) for text, low, high in YEAR_TEXTS if extract_years(text) != (low, high)]
    return {"texts": len(YEAR_TEXTS), "accuracy": round(1 - len(mistakes) / len(YEAR_TEXTS), 3), "mistakes": mistakes}


def _score(key: str, answer: str) -> int:
    return evaluate_knowledge(answer, _rubric(ALL_QUESTIONS[key]))["score"]


def off_subject() -> dict:
    """A good answer to another question is still not an answer to this one."""
    questions = [*TECHNICAL, *SYSTEM_DESIGN]
    scores = [(_score(q.key, other.model), q.key, other.key) for q in questions for other in questions if other is not q]
    return {"pairs": len(scores), "below_50": round(sum(s < 50 for s, _, _ in scores) / len(scores), 3), "highest": sorted(scores, reverse=True)[:5]}


def paraphrased_answers(answers: list[tuple[str, str]] = PARAPHRASED) -> dict:
    """Good answers in other words. A student should not have to guess the expected phrases."""
    rows = [(key, _score(key, answer)) for key, answer in answers]
    return {"answers": len(rows), "at_least_60": sum(score >= 60 for _, score in rows), "scores": rows}


def titles() -> dict:
    mistakes = [(title, (role, level), got) for title, role, level in TITLES if (got := (classify_role(title), extract_seniority(title, None) if role else None)) != (role, level)]
    return {"titles": len(TITLES), "accuracy": round(1 - len(mistakes) / len(TITLES), 3), "mistakes": mistakes}


def places() -> dict:
    mistakes = [(text, wanted, got) for text, wanted in PLACE_TEXTS if (got := parse_places(text)) != wanted]
    return {"places": len(PLACE_TEXTS), "accuracy": round(1 - len(mistakes) / len(PLACE_TEXTS), 3), "mistakes": mistakes}


def pay() -> dict:
    mistakes = []
    for text, wanted in PAY_TEXTS:
        found = extract_pay(text)
        got = (found.low, found.high, found.currency, found.period) if found else None
        if got != wanted:
            mistakes.append((text, wanted, got))
    return {"texts": len(PAY_TEXTS), "accuracy": round(1 - len(mistakes) / len(PAY_TEXTS), 3), "mistakes": mistakes}


def resumes() -> dict:
    """Skills, project titles and months of work read from invented resumes."""
    right = total = 0
    mistakes = []
    for text, skills, projects, months in RESUMES:
        found = analyse_resume(text)
        for name, wanted, got in (
            ("skills", skills, {s["skill"] for s in found["skills"]}),
            ("projects", projects, [p["title"] for p in found["projects"]]),
            ("months", months, [(p["kind"], p["months"]) for p in found["periods"]]),
        ):
            total += 1
            right += got == wanted
            if got != wanted:
                mistakes.append((name, wanted, got))
    return {"resumes": len(RESUMES), "facts": total, "accuracy": round(right / total, 3), "mistakes": mistakes}


def disguised_answers() -> dict:
    """Lists of keywords, denials and empty talk must score below a fair answer."""
    fair = {key: answer for key, _, answer, _ in ANSWERS}
    rows = [(key, answer[:60], _score(key, answer), _score(key, fair[key])) for key, answer in WEAK_IN_DISGUISE]
    return {"answers": len(rows), "caught": sum(bad < good for _, _, bad, good in rows), "scores": rows}


def answer_ranking() -> dict:
    """Does the rubric order weak, fair and strong answers as a person did?"""
    pairs = right = 0
    rows = []
    for key, *answers in ANSWERS:
        scores = [_score(key, answer) for answer in answers]
        rows.append((key, scores))
        for low, high in ((0, 1), (1, 2), (0, 2)):
            pairs += 1
            right += scores[low] < scores[high]
    return {"questions": len(ANSWERS), "pairs": pairs, "pairs_in_order": right, "accuracy": round(right / pairs, 3), "scores": rows}


if __name__ == "__main__":
    extraction = skill_extraction()
    print("Skill extraction:", {k: v for k, v in extraction.items() if k != "mistakes"})
    for item in extraction["mistakes"]:
        print("  ", item)
    years = years_reading()
    print("Years of experience:", {k: v for k, v in years.items() if k != "mistakes"})
    for item in years["mistakes"]:
        print("  ", item)
    ranking = answer_ranking()
    print("Answer review:", {k: v for k, v in ranking.items() if k != "scores"})
    for key, scores in ranking["scores"]:
        print(f"   {key:22}{scores}")
    disguised = disguised_answers()
    print("Weak answers in disguise:", {k: v for k, v in disguised.items() if k != "scores"})
    for row in disguised["scores"]:
        print("  ", *row)
    for name, result in (("Job titles", titles()), ("Places", places()), ("Pay", pay()), ("Resumes", resumes()), ("Good answers in other words", paraphrased_answers()), ("Good answers, not used for tuning", paraphrased_answers(UNSEEN)), ("Answers to another question", off_subject())):
        print(f"{name}:", {k: v for k, v in result.items() if k not in ("mistakes", "scores", "highest")})
        for item in result.get("mistakes") or [row for row in result.get("scores", []) if row[1] < 60] or result.get("highest", []):
            print("  ", item)
    print(f"Catalogue: {len(SKILL_BY_KEY)} skills")
