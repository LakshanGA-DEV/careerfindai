"""Interview sessions: choosing questions, follow-ups, scoring and the final report."""

import random
import re
from collections import Counter
from datetime import timedelta
from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.data.coding_problems import PROBLEM_BY_KEY, PROBLEMS
from app.data.interview_bank import ALL_QUESTIONS, BEHAVIOURAL, SYSTEM_DESIGN, TECHNICAL, BankQuestion
from app.data.roles import ROLE_BY_KEY
from app.data.skills import LEVELS, SKILL_BY_KEY
from app.db.base import utcnow
from app.db.models import (
    InterviewEvaluation,
    InterviewQuestion,
    InterviewResponse,
    InterviewSession,
    JobListing,
    Project,
)
from app.llm.gateway import ModelGateway
from app.llm.prompts import GENERATE_QUESTION, REVIEW_ANSWER
from app.llm.schemas import AnswerReview, GeneratedQuestion
from app.modules.interviews.evaluate import (
    DIMENSION_NAMES,
    WEIGHTS,
    evaluate_behavioural,
    evaluate_coding,
    evaluate_knowledge,
    mid_sentence,
    skipped_result,
    word_stems,
)
from app.modules.learning.curriculum import performance_signals
from app.modules.matching.service import load_candidate

MODES = {"technical": "Technical", "coding": "Coding", "project": "Project discussion", "behavioural": "HR and behavioural"}
MINUTES_PER_QUESTION = {"technical": 5, "coding": 20, "project": 5, "behavioural": 5}
FOLLOW_UP_BELOW = 55
MAX_FOLLOW_UPS = 2
MAX_SHARED_BY = 4  # questions
STALE_AFTER = timedelta(hours=24)


class InterviewError(Exception):
    """A problem the person can fix. The message is shown to them."""


def _rubric(question: BankQuestion) -> dict:
    return {
        "points": [{"label": label, "pattern": pattern} for label, pattern in question.points],
        "traps": [{"pattern": pattern, "correction": correction} for pattern, correction in question.traps],
        "model": question.model,
        "follow_up": question.follow_up,
        "subject": sorted(_subjects()[question.key]),
    }


@lru_cache(maxsize=1)
def _subjects() -> dict[str, set[str]]:
    """The words that set each question apart: they occur in its prompt or example answer and in few others."""
    words = {key: word_stems(f"{q.prompt} {q.model}") for key, q in ALL_QUESTIONS.items()}
    common = Counter(stem for stems in words.values() for stem in stems)
    return {key: {stem for stem in stems if common[stem] <= MAX_SHARED_BY} for key, stems in words.items()}


def _recent_keys(db: Session, user_id: str) -> list[str]:
    return list(
        db.scalars(
            select(InterviewQuestion.bank_key)
            .join(InterviewSession)
            .where(InterviewSession.user_id == user_id, InterviewQuestion.bank_key != "")
            .order_by(InterviewSession.started_at.desc())
            .limit(60)
        )
    )


def _rank(pool: list[BankQuestion], wanted: list[str], weak: set[str], recent: list[str], difficulty: int, rng: random.Random) -> list[BankQuestion]:
    """Weak skills first, then the job's skills, then questions not seen lately, close to the chosen level."""
    def score(question: BankQuestion) -> float:
        value = rng.random() * 0.5
        if question.skill in weak:
            value += 3
        if question.skill in wanted:
            value += 4 - 2 * wanted.index(question.skill) / len(wanted)
        if question.key in recent:
            value -= 5 - 3 * recent.index(question.key) / len(recent)
        return value - 0.8 * abs(question.level - difficulty)

    return sorted(pool, key=score, reverse=True)


def start_session(
    db: Session, user_id: str, mode: str, role_key: str, difficulty: int, duration: int,
    job: JobListing | None = None, company_id: int | None = None, stage: str = "", focus_skill: str = "", rng: random.Random | None = None,
) -> InterviewSession:
    rng = rng or random.Random()
    count = max(1, min(8, duration // MINUTES_PER_QUESTION[mode]))
    session = InterviewSession(
        user_id=user_id, mode=mode, stage=stage, role_key=role_key, company_id=company_id or (job.company_id if job else None),
        job_id=job.id if job else None, difficulty=difficulty, duration_minutes=duration,
    )
    recent = _recent_keys(db, user_id)
    weak = set(performance_signals(db, user_id).weak)
    if mode == "coding":
        questions = _coding_questions(difficulty, count, recent, rng)
    elif mode == "project":
        questions = _project_questions(db, user_id, count, rng)
    elif mode == "behavioural":
        pool = [q for q in BEHAVIOURAL if q.key != "hr-intro" and q.level <= difficulty + 1]
        if stage == "managerial":
            pool = [q for q in pool if q.level >= 2] or pool
        picked = _rank(pool, [], set(), recent, difficulty, rng)[: max(0, count - 1)]
        questions = [_bank_row(q) for q in [ALL_QUESTIONS["hr-intro"], *picked][:count]]
    else:
        questions = _technical_questions(db, user_id, role_key, job, stage, focus_skill, weak, recent, difficulty, count, rng)
    for position, question in enumerate(questions, start=1):
        question.position = position
        session.questions.append(question)
    db.add(session)
    db.commit()
    return session


def _bank_row(question: BankQuestion) -> InterviewQuestion:
    return InterviewQuestion(bank_key=question.key, skill_key=question.skill, prompt=question.prompt, rubric=_rubric(question))


def _technical_questions(db, user_id, role_key, job, stage, focus_skill, weak, recent, difficulty, count, rng) -> list[InterviewQuestion]:
    if job is not None and job.requirements:
        wanted = [r.skill_key for r in job.requirements if r.kind == "required"] + [r.skill_key for r in job.requirements if r.kind != "required"]
    else:
        wanted = list(ROLE_BY_KEY[role_key].core)
    if focus_skill:
        wanted = [focus_skill, *(k for k in wanted if k != focus_skill)]
        pool = [q for q in (*TECHNICAL, *SYSTEM_DESIGN) if q.skill == focus_skill] + [q for q in TECHNICAL if q.skill != focus_skill]
    elif stage == "system-design":
        pool = list(SYSTEM_DESIGN)
        count = max(1, min(count, 2))
    else:
        pool = list(TECHNICAL)
    related = [q for q in pool if q.skill in wanted or q.skill in weak]
    ranked = _rank(related if len(related) >= count else pool, wanted, weak, recent, difficulty, rng)
    if focus_skill:
        ranked.sort(key=lambda q: q.skill != focus_skill)
    # Spread questions over different skills before asking twice about the same one.
    picked, seen = [], set()
    for question in ranked:
        if question.skill not in seen or question.skill == focus_skill:
            picked.append(question)
            seen.add(question.skill)
    picked += [q for q in ranked if q not in picked]
    rows = [_bank_row(q) for q in picked[:count]]
    generated = _generate_question(db, user_id, role_key, job, wanted, {q.skill for q in pool}, [q.prompt for q in picked[:count]], difficulty)
    if generated and rows:
        rows[-1] = generated
    return rows


def _generate_question(db, user_id, role_key, job, wanted, covered, avoid, difficulty) -> InterviewQuestion | None:
    """Ask the model for one question about a job requirement that the bank does not cover."""
    gateway = ModelGateway(db)
    skill = next((k for k in wanted if k not in covered), None)
    if not gateway.enabled or job is None or skill is None:
        return None
    context = next((r.evidence for r in job.requirements if r.skill_key == skill), "")
    outcome = gateway.run(
        GENERATE_QUESTION, GeneratedQuestion, user_id, skill=SKILL_BY_KEY[skill].name, role=ROLE_BY_KEY[role_key].title, level=difficulty,
        context=context, avoid=" | ".join(avoid),
    )
    if outcome is None:
        return None
    made, _ = outcome
    rubric = {
        "points": [{"label": p.label, "pattern": "|".join(re.escape(k.lower()) for k in p.keywords)} for p in made.points],
        "traps": [], "model": made.model_answer, "follow_up": made.follow_up,
    }
    return InterviewQuestion(skill_key=skill, prompt=made.prompt, rubric=rubric, origin="generated")


def _coding_questions(difficulty: int, count: int, recent: list[str], rng: random.Random) -> list[InterviewQuestion]:
    ranked = sorted(PROBLEMS, key=lambda p: (p.key in recent, abs(p.level - difficulty), rng.random()))
    rows = []
    for problem in sorted(ranked[:count], key=lambda p: p.level):
        rows.append(
            InterviewQuestion(
                bank_key=problem.key, skill_key=problem.skill, prompt=problem.title,
                rubric={"time": problem.time, "space": problem.space, "model": f"{problem.approach}\n\n{problem.solution}"},
                problem={
                    "statement": problem.statement, "constraints": list(problem.constraints), "function": problem.function, "starter": problem.starter,
                    "examples": [{"input": i, "output": o} for i, o in problem.examples],
                    "tests": [{"input": i, "output": o} for i, o in (*problem.examples, *problem.tests)],
                },
            )
        )
    return rows


_PROJECT_POINTS = [
    ("The problem it solves", r"problem|user|people|need|because|goal|purpose|help"),
    ("What you built yourself", r"\bi (built|wrote|designed|implemented|created|made|did|worked|used|chose|decided|trained|set up)\b"),
    ("A decision and its trade-off", r"instead|trade|chose|because|compared|alternativ|decided|rather than"),
    ("A result or lesson", r"result|learn|improv|reduc|increas|accura|faster|users|would change|next time|\d"),
]


def _project_questions(db: Session, user_id: str, count: int, rng: random.Random) -> list[InterviewQuestion]:
    projects = db.scalars(select(Project).where(Project.user_id == user_id).order_by(Project.created_at.desc())).all()
    if not projects:
        raise InterviewError("Add at least one project to your profile first, so there is something real to talk about.")
    rows: list[InterviewQuestion] = []

    def add(prompt: str, follow_up: str, skill: str = "", points=None) -> None:
        rubric = {
            "points": [{"label": label, "pattern": pattern} for label, pattern in points or _PROJECT_POINTS], "traps": [],
            "model": "Name the problem in one sentence, then your own part, one decision with the option you rejected, and a result you can support.",
            "follow_up": follow_up,
        }
        rows.append(InterviewQuestion(skill_key=skill, prompt=prompt, rubric=rubric, origin="profile"))

    decision = [_PROJECT_POINTS[1], _PROJECT_POINTS[2], ("How you checked it", r"test|measur|check|compar|monitor|benchmark|verif|evaluat|review"), _PROJECT_POINTS[3]]
    for project in projects[:3]:
        add(f"Walk me through {project.title}. What problem does it solve, and what did you build yourself?", "Which part was hardest, and how did you get past it?")
        for key in project.skills[:2]:
            name = SKILL_BY_KEY[key].inline if key in SKILL_BY_KEY else key
            add(f"You list {name} on {project.title}. Why did you choose it, and what would have been the alternative?", f"What did {name} make harder?", key, decision)
    title = projects[0].title
    add(f"If ten times more people used {title} tomorrow, what would break first and what would you do?", "How would you find out before your users do?", "", decision)
    add(f"What would you do differently if you started {title} again today?", "What stopped you from doing that the first time?", "", decision)
    first, rest = rows[0], rows[1:]
    rng.shuffle(rest)
    return [first, *rest][:count]


# --- Answering ------------------------------------------------------------------------------------------------


def _kind(session: InterviewSession) -> str:
    return {"coding": "coding", "behavioural": "behavioural"}.get(session.mode, "knowledge")


def score_answer(session: InterviewSession, question: InterviewQuestion, response: InterviewResponse) -> dict:
    kind = _kind(session)
    if response.skipped:
        return skipped_result(kind, question.rubric)
    if kind == "coding":
        return evaluate_coding(response.answer, response.code, response.test_results, question.rubric)
    if kind == "behavioural":
        return evaluate_behavioural(response.answer, question.rubric)
    return evaluate_knowledge(response.answer, question.rubric)


def submit_answer(db: Session, session: InterviewSession, question: InterviewQuestion, answer: str, code: str, tests: dict | None, skipped: bool, seconds: int) -> None:
    if session.status != "active":
        raise InterviewError("This interview has already ended.")
    if question.response is not None:
        raise InterviewError("You have already answered this question.")
    response = InterviewResponse(answer=answer, code=code, test_results=tests, skipped=skipped, seconds_spent=seconds)
    question.response = response
    result = score_answer(session, question, response)
    response.evaluation = InterviewEvaluation(evaluator="rubric-v1", score=result["score"], dimensions=result["dimensions"], feedback=result["feedback"])
    if _needs_follow_up(session, question, result, skipped):
        _add_follow_up(session, question, result)
    db.commit()


def _needs_follow_up(session: InterviewSession, question: InterviewQuestion, result: dict, skipped: bool) -> bool:
    used = sum(q.is_follow_up for q in session.questions)
    return session.mode != "coding" and not skipped and not question.is_follow_up and used < MAX_FOLLOW_UPS and result["score"] < FOLLOW_UP_BELOW and bool(question.rubric.get("follow_up"))


def _add_follow_up(session: InterviewSession, question: InterviewQuestion, result: dict) -> None:
    """Probe the first idea the answer missed, as a real interviewer would, or ask the prepared follow-up."""
    points = question.rubric.get("points", [])
    missed = {m.rstrip(".") for m in result["feedback"]["missing"]}
    gaps = [p for p in points if p["label"] in missed]
    if session.mode == "technical" and gaps:
        prompt = f"Let's stay on that for a moment. How does this fit in: {mid_sentence(gaps[0]['label'])}?"
        rubric = {"points": gaps[:2], "traps": question.rubric.get("traps", []), "model": question.rubric["model"], "follow_up": ""}
    else:
        prompt = question.rubric["follow_up"]
        rubric = {"points": points, "traps": [], "model": question.rubric["model"], "follow_up": ""}
    session.questions.append(
        InterviewQuestion(position=question.position + 0.5, skill_key=question.skill_key, prompt=prompt, rubric=rubric, is_follow_up=True, origin=question.origin)
    )


# --- Finishing ------------------------------------------------------------------------------------------------


def finish_session(db: Session, session: InterviewSession) -> InterviewSession:
    """Close the session and write its report. Unanswered questions are not counted against the person."""
    if session.status == "completed":
        return session
    answered = [q for q in session.questions if q.response is not None]
    if not any(not q.response.skipped for q in answered):
        session.status, session.finished_at = "abandoned", utcnow()
        db.commit()
        return session
    _model_reviews(db, session, answered)
    session.report = build_report(session, answered)
    session.overall_score = session.report["overall"]
    session.status, session.finished_at = "completed", utcnow()
    db.commit()
    return session


def _model_reviews(db: Session, session: InterviewSession, answered: list[InterviewQuestion]) -> None:
    """Optionally replace rubric feedback with a validated model review. Failures leave the rubric in place."""
    gateway = ModelGateway(db)
    if not gateway.enabled or session.mode in ("coding", "behavioural"):
        return
    for question in answered:
        response = question.response
        if response.skipped or len(response.answer) < 30:
            continue
        outcome = gateway.run(
            REVIEW_ANSWER, AnswerReview, session.user_id, question=question.prompt, points="; ".join(p["label"] for p in question.rubric["points"]),
            role=ROLE_BY_KEY[session.role_key].title, answer=response.answer[:4000],
        )
        if outcome is None:
            continue
        review, model = outcome
        dimensions = {"correctness": review.correctness, "reasoning": review.reasoning, "communication": review.communication, "practical": review.practical}
        evaluation = response.evaluation
        evaluation.evaluator = f"model:{model}"[:80]
        evaluation.dimensions = dimensions
        evaluation.score = round(sum(dimensions[k] * w for k, w in WEIGHTS["knowledge"].items()))
        evaluation.feedback = evaluation.feedback | {
            "strengths": review.strengths, "missing": review.missing, "incorrect": review.incorrect, "example_answer": review.improved_answer,
        }


def build_report(session: InterviewSession, answered: list[InterviewQuestion]) -> dict:
    evaluations = [(q, q.response.evaluation) for q in answered]
    names = list(evaluations[0][1].dimensions)
    dimensions = [
        {"key": name, "name": DIMENSION_NAMES[name], "score": round(sum(e.dimensions[name] for _, e in evaluations) / len(evaluations))} for name in names
    ]
    by_skill: dict[str, list[int]] = {}
    for question, evaluation in evaluations:
        if question.skill_key:
            by_skill.setdefault(question.skill_key, []).append(evaluation.score)
    skills = sorted(
        ({"skill": k, "name": SKILL_BY_KEY[k].name if k in SKILL_BY_KEY else k, "score": round(sum(v) / len(v))} for k, v in by_skill.items()),
        key=lambda s: s["score"],
    )
    best = max(evaluations, key=lambda pair: pair[1].score)
    worst = min(evaluations, key=lambda pair: pair[1].score)
    unique = lambda items: list(dict.fromkeys(items))  # noqa: E731
    return {
        "overall": round(sum(e.score for _, e in evaluations) / len(evaluations)),
        "dimensions": dimensions,
        "skills": skills,
        "revise": [s for s in skills if s["score"] < 60 and s["skill"] in SKILL_BY_KEY],
        "strengths": unique(s for _, e in sorted(evaluations, key=lambda p: -p[1].score) for s in e.feedback["strengths"])[:5],
        "improve": unique(s for _, e in evaluations for s in e.feedback["improvements"])[:5],
        "answered": sum(not q.response.skipped for q in answered),
        "skipped": sum(q.response.skipped for q in answered),
        "not_reached": len(session.questions) - len(answered),
        "best_question": best[0].prompt,
        "hardest_question": worst[0].prompt,
        "evaluators": unique(e.evaluator for _, e in evaluations),
    }


def close_stale(db: Session, user_id: str) -> None:
    """Interrupted interviews can be resumed for a day. After that they are closed with what was answered."""
    stale = db.scalars(
        select(InterviewSession)
        .where(InterviewSession.user_id == user_id, InterviewSession.status == "active", InterviewSession.started_at < utcnow() - STALE_AFTER)
        .options(selectinload(InterviewSession.questions).selectinload(InterviewQuestion.response).selectinload(InterviewResponse.evaluation))
    ).all()
    for session in stale:
        finish_session(db, session)


def suggested_setup(db: Session, user_id: str) -> dict:
    """Smart defaults, so an interview can start with one press."""
    candidate = load_candidate(db, user_id)
    weak = list(performance_signals(db, user_id).weak)
    level = {"fresher": 1, "internship": 1, "under-1": 1, "1-2": 2, "3-5": 2}.get(candidate.category, 3)
    focus = next((k for k in weak if any(q.skill == k for q in TECHNICAL)), "")
    return {"mode": "technical", "difficulty": level, "duration": 20, "role": candidate.roles[0] if candidate.roles else "software-engineer", "focus_skill": focus, "focus_name": SKILL_BY_KEY[focus].name if focus else ""}


__all__ = ["LEVELS", "MODES", "PROBLEM_BY_KEY", "InterviewError", "close_stale", "finish_session", "start_session", "submit_answer", "suggested_setup"]
