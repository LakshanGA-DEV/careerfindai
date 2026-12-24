from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, Db, limit, owned, track
from app.api.routes.jobs import load_job
from app.core.clock import today
from app.data.coding_problems import PROBLEM_BY_KEY
from app.data.roles import ROLE_BY_KEY
from app.data.skills import SKILL_BY_KEY
from app.db.base import utcnow
from app.db.models import Company, InterviewQuestion, InterviewResponse, InterviewSession, JobListing
from app.llm.gateway import ModelGateway
from app.modules.interviews.evaluate import DIMENSION_NAMES
from app.modules.interviews.service import (
    MODES,
    InterviewError,
    close_stale,
    finish_session,
    start_session,
    submit_answer,
    suggested_setup,
)
from app.modules.learning.curriculum import active_plan, adapt_plan
from app.modules.learning.planner import rebuild_schedule

router = APIRouter(prefix="/interviews", tags=["interviews"])

_LOAD = selectinload(InterviewSession.questions).selectinload(InterviewQuestion.response).selectinload(InterviewResponse.evaluation)
LIMITS = [
    "Scores are practice indicators. They do not predict hiring decisions.",
    "The built-in review looks for the ideas a strong answer covers. It can miss a good answer in unusual words and cannot check every fact.",
    "Questions are original practice questions, not ones an employer has shared.",
]


class StartBody(BaseModel):
    mode: Literal["technical", "coding", "project", "behavioural"]
    role: str = ""
    difficulty: int = Field(default=1, ge=1, le=3)
    duration: int = Field(default=20, ge=5, le=60)
    job_id: str | None = None
    company: str = ""
    stage: str = Field(default="", max_length=40)
    focus_skill: str = ""


class AnswerBody(BaseModel):
    question_id: int
    answer: str = Field(default="", max_length=8000)
    code: str = Field(default="", max_length=20000)
    tests_passed: int | None = Field(default=None, ge=0, le=100)
    skipped: bool = False
    seconds: int = Field(default=0, ge=0, le=7200)


def _load(db: Db, session_id: str, user) -> InterviewSession:
    return owned(db.scalar(select(InterviewSession).where(InterviewSession.id == session_id).options(_LOAD)), user)


def _question_out(question: InterviewQuestion) -> dict:
    """What the candidate may see during the interview. Rubrics stay on the server."""
    return {
        "id": question.id, "prompt": question.prompt, "skill": SKILL_BY_KEY[question.skill_key].name if question.skill_key in SKILL_BY_KEY else "",
        "is_follow_up": question.is_follow_up, "answered": question.response is not None, "problem": question.problem, "origin": question.origin,
        "answer": question.response.answer if question.response else "",
    }


def _header(db: Db, session: InterviewSession) -> dict:
    company = db.get(Company, session.company_id) if session.company_id else None
    job = db.get(JobListing, session.job_id) if session.job_id else None
    return {
        "id": session.id, "mode": session.mode, "mode_name": MODES[session.mode], "stage": session.stage, "role": ROLE_BY_KEY[session.role_key].title,
        "company": {"slug": company.slug, "name": company.name} if company else None, "job": {"id": job.id, "title": job.title} if job else None,
        "difficulty": session.difficulty, "duration": session.duration_minutes, "status": session.status, "started_at": session.started_at,
        "finished_at": session.finished_at, "score": session.overall_score,
    }


def _active_view(db: Db, session: InterviewSession) -> dict:
    elapsed = (utcnow() - session.started_at).total_seconds()
    ordered = sorted(session.questions, key=lambda q: q.position)
    return _header(db, session) | {
        "seconds_left": max(0, round(session.duration_minutes * 60 - elapsed)), "questions": [_question_out(q) for q in ordered],
        "current": next((q.id for q in ordered if q.response is None), None),
    }


@router.get("/setup")
def interview_setup(db: Db, user: CurrentUser) -> dict:
    close_stale(db, user.id)
    active = db.scalar(select(InterviewSession).where(InterviewSession.user_id == user.id, InterviewSession.status == "active").order_by(InterviewSession.started_at.desc()))
    return {"suggested": suggested_setup(db, user.id), "active": _header(db, active) if active else None, "modes": MODES, "review": "model" if ModelGateway(db).enabled else "rubric", "voice_available": False}


@router.get("")
def list_interviews(db: Db, user: CurrentUser) -> list[dict]:
    rows = db.scalars(select(InterviewSession).where(InterviewSession.user_id == user.id).order_by(InterviewSession.started_at.desc()).limit(50)).all()
    return [_header(db, s) for s in rows]


@router.post("", status_code=201, dependencies=[limit("interview", 30, 3600)])
def start_interview(body: StartBody, db: Db, user: CurrentUser) -> dict:
    suggested = suggested_setup(db, user.id)
    job = load_job(db, body.job_id) if body.job_id else None
    role = body.role or (job.role_key if job else suggested["role"])
    if role not in ROLE_BY_KEY or (body.focus_skill and body.focus_skill not in SKILL_BY_KEY):
        raise HTTPException(422, "Choose values from the lists.")
    company = db.scalar(select(Company).where(Company.slug == body.company)) if body.company else None
    try:
        session = start_session(
            db, user.id, body.mode, role, body.difficulty, body.duration, job=job, company_id=company.id if company else None, stage=body.stage, focus_skill=body.focus_skill
        )
    except InterviewError as error:
        raise HTTPException(400, str(error)) from error
    track(db, user.id, "interview_started")
    db.commit()
    return _active_view(db, session)


@router.get("/{session_id}")
def read_interview(session_id: str, db: Db, user: CurrentUser) -> dict:
    session = _load(db, session_id, user)
    if session.status == "active":
        return _active_view(db, session)
    return _header(db, session) | {"questions": []}


@router.post("/{session_id}/answers")
def answer_question(session_id: str, body: AnswerBody, db: Db, user: CurrentUser) -> dict:
    session = _load(db, session_id, user)
    question = next((q for q in session.questions if q.id == body.question_id), None)
    if question is None:
        raise HTTPException(404, "This question is not part of the interview.")
    if not body.skipped and not body.answer.strip() and not body.code.strip():
        raise HTTPException(422, "Write an answer, or skip the question.")
    tests = None
    if session.mode == "coding" and body.tests_passed is not None:
        total = len(question.problem["tests"])
        tests = {"passed": min(body.tests_passed, total), "total": total}
    try:
        submit_answer(db, session, question, body.answer, body.code, tests, body.skipped, body.seconds)
    except InterviewError as error:
        raise HTTPException(409, str(error)) from error
    return _active_view(db, session)


@router.post("/{session_id}/finish")
def finish_interview(session_id: str, db: Db, user: CurrentUser) -> dict:
    """Score the interview and let the result adjust the learning plan."""
    session = _load(db, session_id, user)
    was_open = session.status == "active"
    finish_session(db, session)
    changed = False
    if was_open and session.status == "completed":
        track(db, user.id, "interview_completed")
        db.commit()
        before = active_plan(db, user.id)
        after = adapt_plan(db, user.id, "Your interview practice showed something to work on.")
        changed = bool(before and after and before.id != after.id)
        if changed:
            rebuild_schedule(db, user.id, today())
    return _header(db, session) | {"plan_changed": changed}


@router.get("/{session_id}/report")
def read_report(session_id: str, db: Db, user: CurrentUser) -> dict:
    session = _load(db, session_id, user)
    if session.report is None:
        raise HTTPException(409 if session.status == "active" else 404, "There is no report for this interview yet.")
    earlier = db.scalars(
        select(InterviewSession)
        .where(InterviewSession.user_id == user.id, InterviewSession.mode == session.mode, InterviewSession.status == "completed", InterviewSession.finished_at < session.finished_at)
        .order_by(InterviewSession.finished_at.desc())
    ).first()
    questions = []
    for q in sorted(session.questions, key=lambda q: q.position):
        if q.response is None:
            continue
        e = q.response.evaluation
        questions.append(
            _question_out(q) | {
                "code": q.response.code, "tests": q.response.test_results, "skipped": q.response.skipped, "score": e.score, "seconds": q.response.seconds_spent,
                "dimensions": [{"key": k, "name": DIMENSION_NAMES[k], "score": v} for k, v in e.dimensions.items()], "feedback": e.feedback,
                "reviewed_by": "Language model" if e.evaluator.startswith("model:") else "Built-in rubric",
                "approach": PROBLEM_BY_KEY[q.bank_key].approach if q.bank_key in PROBLEM_BY_KEY else "",
            }
        )
    return _header(db, session) | {
        "report": session.report, "questions": questions, "limits": LIMITS,
        "previous": {"score": earlier.overall_score, "at": earlier.finished_at} if earlier else None,
    }


@router.delete("/{session_id}", status_code=204)
def delete_interview(session_id: str, db: Db, user: CurrentUser) -> None:
    db.delete(_load(db, session_id, user))
    db.commit()


