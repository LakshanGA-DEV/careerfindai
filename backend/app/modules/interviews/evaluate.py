"""Rubric-based evaluation of practice answers.

The same answer always gets the same score. The rubric looks for the ideas a strong answer covers, how the
answer is organised and whether it gives reasons and examples. It cannot judge tone, or facts outside its
question, and the report says so.
"""

import re
from functools import lru_cache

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

_REASONING = re.compile(r"\b(because|since|otherwise|to avoid|so(?! (far|on|much|many|called)\b)|but|therefore|trade-?offs?|however|depends|instead|which means|as a result|the reason|if .{3,60} then|on the other hand|whereas|alternativ\w+|downside|cost of)\b", re.I)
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


# Everyday small words. Real sentences are full of them, and lists of keywords are not.
_SMALL_WORDS = frozenset(
    "a an the and or but if when while so because that which who this these those it its is are was were be been being am i my me we our you your they their he she "
    "to of in on at by for from with without into over under as than then not no do does did done have has had can could will would should may might must "
    "there here what how why where each every any all some more most less one two only also just such same other another instead after before until still very".split()
)
# "never use X", "no need to check X", "X does not help": the idea is named, but turned down.
_DENIAL = re.compile(
    r"\b(never|no need (to|for)|not (need|have|want|necessary|worth)( to)?|(do|does|did|would|should|can|could|is|are|was)(n't| not)|cannot|useless|pointless|waste of)\b(?:\W+\w+){0,3}\W*$", re.I
)
_DENIED_AFTER = re.compile(r"^\W*(?:\w+\W+){0,2}?(never (help|work|matter)s?|(is|are) (useless|pointless|not (needed|necessary|useful))|(do|does)(n't| not) (help|matter|work|prevent))\b", re.I)


_NEGATIVE_IDEA = re.compile(r"\b(no|not|never|without|avoid|n't|misleads?|useless)\b")


_COSTS = {"1": "1", "one": "1", "constant": "1", "n": "n", "m": "m", "log n": "log n", "n log n": "n log n", "n squared": "n^2", "n square": "n^2", "n plus m": "n + m", "n + m": "n + m", "n times m": "n * m"}
_SPOKEN_COST = re.compile(r"\b(?:big[ -]?)?o(?:h)? (?:of )?(" + "|".join(sorted(_COSTS, key=len, reverse=True)).replace("+", r"\+") + r")\b")


def as_written(text: str) -> str:
    """Lower case, with spoken costs as they are written: "big o of n squared" becomes "o(n^2)"."""
    return _SPOKEN_COST.sub(lambda m: f"o({_COSTS[m.group(1)]})", text.lower())


def prose(text: str) -> float:
    """1 for ordinary sentences, close to 0 for a list of terms."""
    words = re.findall(r"[a-z']+", text.lower())
    if len(words) < 4:
        return 0.5 if words else 0.0
    share = sum(w in _SMALL_WORDS or "'" in w for w in words) / len(words)
    return max(0.15, min(1.0, (share - 0.06) / 0.16))


def _alternatives(pattern: str) -> list[str]:
    """Split "a|b(c|d)|e" at its outer bars only."""
    parts, depth, start, index = [], 0, 0, 0
    while index < len(pattern):
        char = pattern[index]
        if char == "\\":
            index += 1
        elif char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
        elif char == "|" and depth == 0:
            parts.append(pattern[start:index])
            start = index + 1
        index += 1
    return [*parts, pattern[start:]]


@lru_cache(maxsize=2048)
def whole_words(pattern: str) -> re.Pattern[str]:
    """An idea starts where a word starts: "ack" is not in "back", and "id" is not in "video" or "ideal"."""
    parts = []
    for part in _alternatives(pattern):
        if re.fullmatch(r"[a-z]{1,3}", part):
            part += r"(?:s|es|[a-z]?(?:ed|ing))?(?![a-z])"  # log, logs, logged, logging
        parts.append(rf"(?<![a-z0-9])(?:{part})" if re.match(r"\(*(\?:)?[a-z0-9]", part) else f"(?:{part})")
    return re.compile("|".join(parts), re.S)


def mentions(label: str, pattern: str, text: str) -> tuple[bool, bool]:
    """Whether the idea is stated, and whether it is named only to turn it down."""
    denied = False
    rule = whole_words(pattern)
    if _NEGATIVE_IDEA.search(f"{label.lower()} {pattern}"):
        return bool(rule.search(text)), False  # the idea itself is a "do not"
    for match in rule.finditer(text):
        start = max(text.rfind(mark, 0, match.start()) for mark in ".!?;,\n") + 1
        if _DENIAL.search(text[start : match.start()]) or _DENIED_AFTER.search(text[match.end() : match.end() + 50]):
            denied = True
        else:
            return True, False
    return False, denied


def word_stems(text: str) -> set[str]:
    """Words cut to their first five letters, so "partition" and "partitioned" count as one."""
    return {w[:5] for w in re.findall(r"[a-z][a-z0-9_]{2,}", text.lower()) if w not in _SMALL_WORDS}


def on_subject(text: str, subject: list[str]) -> float:
    """1 when the answer uses words that belong to this question. General advice that would suit any question gets less."""
    if not subject:
        return 1.0
    return (0.4, 0.9, 1.0)[min(2, len(word_stems(text) & set(subject)))]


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
    lowered = as_written(text)
    points = rubric.get("points", [])
    checked = [(p["label"], *mentions(p["label"], p["pattern"], lowered)) for p in points]
    hits = [label for label, stated, _ in checked if stated]
    denied = [label for label, _, turned_down in checked if turned_down]
    missing = [label for label, stated, turned_down in checked if not stated and not turned_down]
    incorrect = [t["correction"] for t in rubric.get("traps", []) if re.search(t["pattern"], lowered, re.S)]
    incorrect += [f"You seem to argue against this idea, which belongs in the answer: {mid_sentence(label)}." for label in denied]
    words = _words(text)
    coverage = len(hits) / len(points) if points else 0
    # Naming key terms without explaining them is not a full answer.
    substance = min(1.0, words / (9 * max(1, len(hits)))) if hits else 0
    flow = prose(text)
    subject = on_subject(lowered, rubric.get("subject", []))
    correctness = max(0, round(100 * coverage * (0.4 + 0.6 * substance) * flow * subject) - 20 * len(incorrect))
    # Clear talk about something else is not an answer, so the other parts follow how much of it is on the subject.
    on_topic = (0.2 + 0.8 * min(1.0, coverage / 0.4)) * flow * subject * (0.6 if incorrect and correctness < 30 else 1)
    reasons = sum(1 for _ in _REASONING.finditer(text))
    reasoning = round(min(100, 25 * coverage + 30 * min(reasons, 2.5)) * on_topic)
    practical = round(min(100, 25 * bool(hits) + 45 * bool(_EXAMPLE.search(text)) + 15 * bool(_NUMBER.search(text)) + 15 * coverage) * on_topic)
    communication, notes = _communication(text)
    communication = round(communication * on_topic)
    if words >= 5 and flow < 0.6:
        notes.insert(0, "Turn the key words into sentences that say how the ideas are connected.")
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
        labels = [(p["label"], whole_words(p["pattern"]).search(text.lower())) for p in rubric["points"]]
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
    if words and (flow := prose(text)) < 1:
        structure, relevance, practical, communication = (round(value * flow) for value in (structure, relevance, practical, communication))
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
    lowered = as_written(answer)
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
