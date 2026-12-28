"""Knowledge checks: question delivery, marking and what a result proves."""

import hashlib
import random
import time
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data.quizzes import QUIZZES
from app.data.skills import SKILL_BY_KEY
from app.db.base import utcnow
from app.db.models import AssessmentAttempt, CandidateSkill, SkillEvidence
from app.modules.matching.service import touch_profile

CHECK_LENGTH = 6


def _shuffled(skill: str, seed: str, seen: frozenset[int] = frozenset()) -> list[tuple[int, list[str]]]:
    """Questions and option order for one attempt. The same seed and history always give the same check.

    Questions from the last attempt come back only when the pool is too small. Easy, middle and hard ones are mixed.
    """
    rng = random.Random(f"{skill}:{seed}")
    pool = QUIZZES[skill]
    by_level: dict[int, list[int]] = {}
    for index in sorted(range(len(pool)), key=lambda _: rng.random()):
        by_level.setdefault(pool[index][0], []).append(index)
    for group in by_level.values():
        group.sort(key=lambda index: index in seen)
    chosen: list[int] = []
    for level, wanted in ((3, 2), (1, 1), (2, CHECK_LENGTH)):
        chosen += by_level.get(level, [])[:wanted]
    left = sorted((i for i in range(len(pool)) if i not in chosen), key=lambda index: (index in seen, rng.random()))
    chosen = (chosen + left)[:CHECK_LENGTH]
    chosen.sort(key=lambda index: (pool[index][0], rng.random()))
    result = []
    for index in chosen:
        _, _, correct, wrong, _ = pool[index]
        options = [correct, *wrong]
        rng.shuffle(options)
        result.append((index, options))
    return result


def _new_seed() -> str:
    """The time in milliseconds and one random digit, so marking can look at the same history as the check did."""
    return f"{int(time.time() * 1000):011x}{random.randrange(16):x}"


def _last_seen(db: Session, user_id: str, skill: str, seed: str) -> frozenset[int]:
    """Questions of the last attempt before this check was handed out. Later attempts must not change its questions."""
    handed_out = datetime.fromtimestamp(int(seed[:11], 16) / 1000, UTC)
    answers = db.scalar(
        select(AssessmentAttempt.answers).where(AssessmentAttempt.user_id == user_id, AssessmentAttempt.skill_key == skill, AssessmentAttempt.created_at < handed_out)
        .order_by(AssessmentAttempt.created_at.desc()).limit(1)
    )
    return frozenset(a["id"] for a in answers or [])


def build_check(db: Session, user_id: str, skill: str) -> dict:
    seed = _new_seed()
    questions = [{"id": index, "question": QUIZZES[skill][index][1], "options": options} for index, options in _shuffled(skill, seed, _last_seen(db, user_id, skill, seed))]
    return {"skill": skill, "name": SKILL_BY_KEY[skill].name, "seed": seed, "questions": questions}


def level_from_result(answers: list[dict]) -> int:
    """What a check can show: at most Advanced, and only when every hard question is right."""
    share = sum(a["correct"] for a in answers) / len(answers)
    hard = [a for a in answers if a["level"] == 3]
    if share >= 0.8:
        return 3 if share == 1 and hard else 2
    return 1 if share >= 0.5 else 0


def mark_check(db: Session, user_id: str, skill: str, seed: str, choices: dict[int, str]) -> AssessmentAttempt:
    # The same check sent twice, after a lost connection or a double click, is one attempt.
    attempt_id = hashlib.sha256(f"{user_id}:{skill}:{seed}".encode()).hexdigest()[:32]
    if known := db.get(AssessmentAttempt, attempt_id):
        return known
    answers = []
    for index, _options in _shuffled(skill, seed, _last_seen(db, user_id, skill, seed)):
        level, question, correct, _, explanation = QUIZZES[skill][index]
        choice = choices.get(index, "")
        answers.append({"id": index, "level": level, "question": question, "chosen": choice, "answer": correct, "correct": choice == correct, "explanation": explanation})
    right = sum(a["correct"] for a in answers)
    level = level_from_result(answers)
    attempt = AssessmentAttempt(
        id=attempt_id, user_id=user_id, skill_key=skill, score=round(100 * right / len(answers)), correct=right, total=len(answers), assessed_level=level, answers=answers,
    )
    db.add(attempt)
    row = db.scalar(select(CandidateSkill).where(CandidateSkill.user_id == user_id, CandidateSkill.skill_key == skill))
    if row is None and level == 0:
        db.commit()  # a check that shows nothing does not add a skill to the profile
        return attempt
    if row is None:
        row = CandidateSkill(user_id=user_id, skill_key=skill, claimed_level=max(1, min(level, 2)), source="assessment")
        db.add(row)
    row.assessed_level, row.assessed_at = level, utcnow()
    if level >= 2 and not any(e.kind == "assessment" for e in row.evidence):
        row.evidence.append(SkillEvidence(kind="assessment", detail=f"Scored {attempt.score} percent in a {SKILL_BY_KEY[skill].name} check"))
    touch_profile(db, user_id)
    db.commit()
    return attempt


def open_mistakes(db: Session, user_id: str, limit: int = 60) -> list[dict]:
    """Every question whose latest answer was wrong. Answering it right in a later check takes it off the list."""
    latest: dict[tuple[str, int], dict] = {}
    for attempt in db.scalars(select(AssessmentAttempt).where(AssessmentAttempt.user_id == user_id).order_by(AssessmentAttempt.created_at)):
        if attempt.skill_key not in SKILL_BY_KEY:
            continue
        for answer in attempt.answers:
            latest[(attempt.skill_key, answer["id"])] = answer | {"skill": attempt.skill_key, "name": SKILL_BY_KEY[attempt.skill_key].name, "at": attempt.created_at}
    rows = sorted((a for a in latest.values() if not a["correct"]), key=lambda a: a["at"], reverse=True)
    return [{k: r[k] for k in ("skill", "name", "id", "question", "chosen", "answer", "explanation", "at")} for r in rows[:limit]]
