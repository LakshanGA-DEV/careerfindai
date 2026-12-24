"""Prints measured quality of the rule-based extraction and answer review.

    python -m evaluation.run
"""

from app.data.interview_bank import ALL_QUESTIONS
from app.data.skills import SKILL_BY_KEY
from app.modules.interviews.evaluate import evaluate_knowledge
from app.modules.jobs.extract import extract_requirements, extract_years
from evaluation.datasets import ANSWERS, JOB_TEXTS, WEAK_IN_DISGUISE, YEAR_TEXTS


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
    q = ALL_QUESTIONS[key]
    rubric = {"points": [{"label": n, "pattern": p} for n, p in q.points], "traps": [{"pattern": p, "correction": c} for p, c in q.traps], "model": q.model}
    return evaluate_knowledge(answer, rubric)["score"]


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
    print(f"Catalogue: {len(SKILL_BY_KEY)} skills")
