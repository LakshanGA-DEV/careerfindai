"""Prints measured quality of the rule-based extraction and answer review.

    python -m evaluation.run
"""

from app.data.interview_bank import ALL_QUESTIONS
from app.data.skills import SKILL_BY_KEY
from app.modules.interviews.evaluate import evaluate_knowledge
from app.modules.jobs.extract import extract_requirements
from evaluation.datasets import ANSWERS, JOB_TEXTS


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


def answer_ranking() -> dict:
    """Does the rubric order weak, fair and strong answers as a person did?"""
    pairs = right = 0
    rows = []
    for key, *answers in ANSWERS:
        q = ALL_QUESTIONS[key]
        rubric = {"points": [{"label": n, "pattern": p} for n, p in q.points], "traps": [{"pattern": p, "correction": c} for p, c in q.traps], "model": q.model}
        scores = [evaluate_knowledge(a, rubric)["score"] for a in answers]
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
    ranking = answer_ranking()
    print("Answer review:", {k: v for k, v in ranking.items() if k != "scores"})
    for key, scores in ranking["scores"]:
        print(f"   {key:22}{scores}")
    print(f"Catalogue: {len(SKILL_BY_KEY)} skills")
