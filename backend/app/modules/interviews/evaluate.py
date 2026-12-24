"""Rubric-based evaluation of practice answers.

The same answer always gets the same score. The rubric looks for the ideas a strong answer covers, how the
answer is organised and whether it gives reasons and examples. It cannot judge tone, or facts outside its
question, and the report says so.
"""

import re

WEIGHTS = {
    "knowledge": {"correctness": 0.5, "reasoning": 0.2, "communication": 0.15, "practical": 0.15},
    "coding": {"correctness": 0.55, "efficiency": 0.25, "communication": 0.2},
    "behavioural": {"structure": 0.4, "relevance": 0.2, "practical": 0.2, "communication": 0.2},
}
DIMENSION_NAMES = {
    "correctness": "Technical correctness",
    "reasoning": "Problem solving",
    "communication": "Communication",
    "practical": "Practical understanding",
    "efficiency": "Efficiency",
    "structure": "Answer structure",
    "relevance": "Relevance",
}

_REASONING = re.compile(r"\b(because|so that|therefore|trade-?offs?|however|depends|instead|which means|as a result|the reason|if .{3,60} then|on the other hand|whereas|alternativ\w+|downside|cost of)\b", re.I)
_EXAMPLE = re.compile(r"\b(for example|for instance|such as|e\.g|in my project|i built|i used|we used|i would|when i|in practice|at my)\b", re.I)
_STRUCTURE = re.compile(r"\b(first|second|then|next|after that|finally|to start|in short|overall|to summari[sz]e|the main)\b", re.I)
_FILLER = re.compile(r"\b(um+|uh+|basically|actually|you know|kind of|sort of|i guess|like,)\b", re.I)
_NUMBER = re.compile(r"\d")

STAR = {
    "Situation": re.compile(r"\b(when|while|during|last (year|month|semester|week)|in my|at (my|our)|we were|our team|project|there was|had a)\b", re.I),
    "Task": re.compile(r"\b(my (task|role|job|responsibility|goal)|i (was|were) (asked|responsible|supposed)|i (had|needed|wanted) to|goal|responsib\w+|deadline|needed to|we (had|needed) to)\b", re.I),
    "Action": re.compile(r"\bi (then |first |also |quickly |immediately )?(decided|built|wrote|asked|talked|spoke|called|created|organi[sz]ed|suggested|proposed|changed|split|set up|tested|explained|listened|planned|led|fixed|worked|started|made|met|shared|reviewed|learned|studied|told|scheduled|broke|prioriti[sz]ed|helped|researched|designed|moved|offered)\b", re.I),
    "Result": re.compile(r"\b(result|in the end|finally|as a consequence|we (delivered|finished|won|shipped|launched|completed|managed)|it (worked|reduced|increased|improved|helped)|which (reduced|increased|improved|led|meant)|outcome|on time|learned that|since then|by \d+)\b", re.I),
}


def mid_sentence(label: str) -> str:
    """Lower the first letter, but leave acronyms such as SQL or INNER alone."""
    return label if label[1:2].isupper() else label[:1].lower() + label[1:]


def _words(text: str) -> int:
    return len(re.findall(r"[\w'-]+", text))


def _communication(text: str, low: int = 45, high: int = 260) -> tuple[int, list[str]]:
    """Clarity signals: enough detail, manageable sentences, signposting, few fillers."""
    words = _words(text)
    if words == 0:
        return 0, []
    notes = []
    score = 100.0
    if words < low:
        score *= words / low
        notes.append("Give a little more detail. Two or three more sentences would make this easier to follow.")
    elif words > high:
        score -= min(25, (words - high) * 0.1)
        notes.append("Lead with the main point. This answer would be stronger if it were shorter.")
    sentences = [s for s in re.split(r"[.!?\n]+", text) if s.strip()]
    if words / max(1, len(sentences)) > 32:
        score -= 15
        notes.append("Break long sentences into shorter ones.")
    if words >= 60 and not _STRUCTURE.search(text) and len(sentences) < 4:
        score -= 10
        notes.append("Signpost the parts of your answer with words such as first, then and finally.")
    if len(_FILLER.findall(text)) >= 3:
        score -= 10
        notes.append("Remove filler words.")
    return max(2, round(score)), notes


def _overall(kind: str, dimensions: dict[str, int]) -> int:
    weights = WEIGHTS[kind]
    return round(sum(dimensions[name] * weight for name, weight in weights.items()))


def evaluate_knowledge(answer: str, rubric: dict) -> dict:
    text = answer.strip()
    lowered = text.lower()
    points = rubric.get("points", [])
    hits = [p["label"] for p in points if re.search(p["pattern"], lowered, re.S)]
    missing = [p["label"] for p in points if p["label"] not in hits]
    incorrect = [t["correction"] for t in rubric.get("traps", []) if re.search(t["pattern"], lowered, re.S)]
    words = _words(text)
    coverage = len(hits) / len(points) if points else 0
    # Naming key terms without explaining them is not a full answer.
    substance = min(1.0, words / (9 * max(1, len(hits)))) if hits else 0
    correctness = max(0, round(100 * coverage * (0.4 + 0.6 * substance)) - 20 * len(incorrect))
    reasons = len(_REASONING.findall(text))
    reasoning = min(100, round(25 * coverage + 30 * min(reasons, 2.5)))
    practical = min(100, 25 * bool(hits) + 45 * bool(_EXAMPLE.search(text)) + 15 * bool(_NUMBER.search(text)) + round(15 * coverage))
    communication, notes = _communication(text)
    dimensions = {"correctness": correctness, "reasoning": reasoning, "communication": communication, "practical": practical}
    strengths = [f"You covered: {mid_sentence(label)}." for label in hits[:4]]
    if reasons >= 2:
        strengths.append("You explained why, not only what.")
    improvements = list(notes)
    if reasons == 0 and words:
        improvements.append("Say why. Words such as because or trade-off show how you think.")
    if words and not _EXAMPLE.search(text):
        improvements.append("Add one concrete example.")
    return _result("knowledge", dimensions, strengths, [f"{label}." for label in missing], incorrect, improvements, rubric, len(hits), len(points))


def evaluate_behavioural(answer: str, rubric: dict) -> dict:
    text = answer.strip()
    words = _words(text)
    if rubric.get("points"):
        labels = [(p["label"], re.search(p["pattern"], text.lower(), re.S)) for p in rubric["points"]]
    else:
        labels = [(name, pattern.search(text)) for name, pattern in STAR.items()]
    hits = [name for name, found in labels if found]
    missing = [name for name, found in labels if not found]
    substance = min(1.0, words / 70)
    structure = round(100 * len(hits) / len(labels) * (0.35 + 0.65 * substance)) if words else 0
    first_person = len(re.findall(r"\bi\b", text, re.I))
    team_only = len(re.findall(r"\bwe\b", text, re.I)) > 2 * max(1, first_person)
    relevance = min(100, round(100 * substance * (0.6 if team_only else 1)))
    practical = min(100, (45 if first_person else 0) + 30 * bool(_NUMBER.search(text)) + (25 if "Result" in hits or rubric.get("points") else 0)) if words else 0
    communication, notes = _communication(text, 70, 320)
    dimensions = {"structure": structure, "relevance": relevance, "practical": practical, "communication": communication}
    strengths = [f"Clear {mid_sentence(name)}." for name in hits] if words else []
    improvements = list(notes)
    if team_only:
        improvements.append("Say what you did yourself. This answer mostly says 'we'.")
    if words and not _NUMBER.search(text):
        improvements.append("Add a number if you honestly have one, such as days saved or people involved.")
    gaps = [f"{name}: this part is hard to find in your answer." for name in missing]
    return _result("behavioural", dimensions, strengths, gaps, [], improvements, rubric, len(hits), len(labels))


def evaluate_coding(answer: str, code: str, tests: dict | None, rubric: dict) -> dict:
    """Score from browser test results, or from the code's presence alone when it was never run."""
    lowered = answer.lower()
    ran = bool(tests and tests.get("total"))
    passed, total = (tests["passed"], tests["total"]) if ran else (0, 0)
    correctness = round(100 * passed / total) if ran else (25 if _words(code) > 12 else 0)
    time_ok = bool(re.search(rubric["time"], lowered))
    space_ok = bool(re.search(rubric["space"], lowered))
    efficiency = 60 * time_ok + 40 * space_ok
    communication, notes = _communication(answer, 25, 220) if answer.strip() else (0, ["Explain your approach and its cost in a few sentences."])
    dimensions = {"correctness": correctness, "efficiency": efficiency, "communication": communication}
    strengths = []
    if ran and passed == total:
        strengths.append("Every test passed.")
    if time_ok:
        strengths.append("You gave a suitable time complexity.")
    gaps = []
    if ran and passed < total:
        gaps.append(f"{total - passed} of {total} tests failed. Check the edge cases.")
    if not ran:
        gaps.append("The code was not run, so correctness could not be checked.")
    if not time_ok:
        gaps.append("State the time complexity of your solution.")
    if not space_ok:
        gaps.append("State how much extra memory it uses.")
    return _result("coding", dimensions, strengths, gaps, [], notes, rubric, passed, total)


def _result(kind, dimensions, strengths, missing, incorrect, improvements, rubric, hits, total) -> dict:
    return {
        "kind": kind,
        "score": _overall(kind, dimensions),
        "dimensions": dimensions,
        "feedback": {
            "strengths": strengths,
            "missing": missing,
            "incorrect": incorrect,
            "improvements": improvements,
            "example_answer": rubric.get("model", ""),
            "points_covered": hits,
            "points_total": total,
        },
    }


def skipped_result(kind: str, rubric: dict) -> dict:
    dimensions = dict.fromkeys(WEIGHTS[kind], 0)
    return _result(kind, dimensions, [], ["You skipped this question."], [], [], rubric, 0, len(rubric.get("points", [])))
