"""Home dashboard, progress analytics, resume comparison and personal data export."""

from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, Db, limit, owned
from app.api.routes.jobs import _LOAD, _brief, load_job
from app.api.routes.profile import read_profile
from app.api.routes.tracking import list_applications
from app.core.clock import local_day, today
from app.data.roles import ROLE_BY_KEY
from app.data.skills import LEVELS, SKILL_BY_KEY
from app.db.base import utcnow
from app.db.models import (
    Application,
    AssessmentAttempt,
    CandidateSkill,
    InterviewSession,
    JobListing,
    MatchResult,
    PlannerTask,
    ProductEvent,
    Project,
    ResumeEvaluation,
    SavedJob,
    UploadedDocument,
)
from app.modules.jobs.ingest import still_open
from app.modules.jobs.views import job_card
from app.modules.learning.curriculum import active_plan, plan_view
from app.modules.learning.gaps import analyse
from app.modules.learning.planner import missed_tasks
from app.modules.matching.service import ensure_matches
from app.modules.profiles.resume_lab import compare

router = APIRouter(tags=["progress"])
_LEARNING_EVENTS = ("lesson_completed", "assessment_taken", "interview_completed")


def _streak(db: Db, user_id: str) -> int:
    """Days in a row with real learning activity, ending today or yesterday."""
    stamps = db.scalars(select(ProductEvent.created_at).where(ProductEvent.user_id == user_id, ProductEvent.name.in_(_LEARNING_EVENTS), ProductEvent.created_at > utcnow() - timedelta(days=120)))
    days = {local_day(s) for s in stamps}
    day = today() if today() in days else today() - timedelta(days=1)
    count = 0
    while day in days:
        count += 1
        day -= timedelta(days=1)
    return count


def _action(kind: str, title: str, detail: str, button: str, link: str) -> dict:
    return {"kind": kind, "title": title, "detail": detail, "button": button, "link": link}


def _next_action(db: Db, user_id: str, plan: dict | None, active: InterviewSession | None, saved: int, interviews: int, matches: int) -> dict:
    """One clear next step, chosen by fixed rules."""
    if active:
        return _action("interview", "Finish your interview", "You left a practice interview open. Your answers are saved.", "Continue interview", f"/interviews/{active.id}")
    if plan is None and saved == 0 and matches:
        return _action("match", "Choose jobs you like", "Save one or two jobs. Your learning plan is then built from what they really ask for.", "See my matches", "/match")
    if plan is None:
        return _action("plan", "Create your learning plan", "It takes one press and uses your skill gaps.", "Create my plan", "/learn")
    missed = missed_tasks(db, user_id, today())
    if missed >= 3:
        return _action("planner", "Reset your week", f"{missed} planned sessions were missed. Move them forward in one step.", "Open planner", "/learn/planner")
    if plan["lessons_done"] >= 3 and interviews == 0:
        return _action("interview", "Try a practice interview", "You have learned enough to test it in conversation.", "Start interview", "/interviews")
    if plan["current"]:
        lesson = plan["current"]["lesson"]
        title = lesson["title"] if lesson else f"Continue {SKILL_BY_KEY[plan['current']['skill']].inline}"
        return _action("lesson", title, plan["current"]["why"], "Continue learning", f"/learn/{plan['current']['skill']}")
    return _action("apply", "Your plan is complete", "Look at new matches or practise with a specific job.", "See my matches", "/match")


@router.get("/dashboard")
def dashboard(db: Db, user: CurrentUser) -> dict:
    ensure_matches(db, user.id)
    profile = read_profile(user, db)
    plan_row = active_plan(db, user.id)
    plan = plan_view(db, user.id, plan_row) if plan_row else None
    base = select(MatchResult).join(JobListing, JobListing.id == MatchResult.job_id).where(MatchResult.user_id == user.id, MatchResult.in_region.is_(True), MatchResult.role_fit >= 0.5, still_open())
    counts = dict(db.execute(select(MatchResult.readiness, func.count()).join(JobListing, JobListing.id == MatchResult.job_id).where(still_open(), MatchResult.user_id == user.id, MatchResult.in_region.is_(True), MatchResult.role_fit >= 0.5).group_by(MatchResult.readiness)).all())
    # A balanced mix: the best few of each group, instead of only the easiest.
    picks: list[dict] = []
    for readiness, take in (("accessible", 2), ("target", 2), ("reach", 1)):
        rows = db.scalars(base.where(MatchResult.readiness == readiness, MatchResult.eligibility != "blocked").order_by(MatchResult.score.desc()).limit(take)).all()
        for row in rows:
            job = db.scalar(select(JobListing).where(JobListing.id == row.job_id).options(*_LOAD))
            picks.append({"job": job_card(job), "match": _brief(row.explanation)})
    interviews = db.scalars(select(InterviewSession).where(InterviewSession.user_id == user.id, InterviewSession.status == "completed").order_by(InterviewSession.finished_at.desc()).limit(5)).all()
    active = db.scalar(select(InterviewSession).where(InterviewSession.user_id == user.id, InterviewSession.status == "active").order_by(InterviewSession.started_at.desc()))
    saved = db.scalar(select(func.count()).select_from(SavedJob).where(SavedJob.user_id == user.id)) or 0
    gaps = analyse(db, user.id)
    due = db.scalars(select(PlannerTask).where(PlannerTask.user_id == user.id, PlannerTask.day == today()).order_by(PlannerTask.position)).all()
    return {
        "name": user.name.split()[0], "role": profile["roles"][0] if profile["roles"] else None, "completeness": profile["completeness"], "streak": _streak(db, user.id),
        "next_action": _next_action(db, user.id, plan, active, saved, len(interviews), sum(counts.values())),
        "readiness": {
            "coverage": gaps["coverage"], "basis": gaps["basis"], "jobs": len(gaps["jobs"]), "covered": len(gaps["covered"]),
            "to_learn": len(gaps["missing"]) + len(gaps["improve"]),
            "top_gaps": [{"skill": g["skill"], "name": g["name"], "why": g["why"]} for g in sorted(gaps["missing"] + gaps["improve"], key=lambda g: -g["priority"])[:3]],
        },
        "match_counts": {k: counts.get(k, 0) for k in ("reach", "target", "accessible")}, "picks": picks,
        "plan": {k: plan[k] for k in ("progress", "current", "lessons_done", "lessons_total")} if plan else None,
        "today": [{"id": t.id, "title": t.title, "minutes": t.minutes, "status": t.status, "skill": t.skill_key, "kind": t.kind} for t in due],
        "interviews": [{"id": s.id, "mode": s.mode, "score": s.overall_score, "at": s.finished_at} for s in interviews],
        "saved": saved, "checks": db.scalar(select(func.count()).select_from(AssessmentAttempt).where(AssessmentAttempt.user_id == user.id)) or 0, "applications": db.scalar(select(func.count()).select_from(Application).where(Application.user_id == user.id)) or 0,
    }


@router.get("/progress")
def progress(db: Db, user: CurrentUser) -> dict:
    skills = db.scalars(select(CandidateSkill).where(CandidateSkill.user_id == user.id).options(selectinload(CandidateSkill.evidence))).all()
    shown = {k for p in db.scalars(select(Project).where(Project.user_id == user.id)) for k in p.skills}
    attempts = db.scalars(select(AssessmentAttempt).where(AssessmentAttempt.user_id == user.id).order_by(AssessmentAttempt.created_at)).all()
    interviews = db.scalars(select(InterviewSession).where(InterviewSession.user_id == user.id, InterviewSession.status == "completed").order_by(InterviewSession.finished_at)).all()
    plan_row = active_plan(db, user.id)
    plan = plan_view(db, user.id, plan_row) if plan_row else None
    since = utcnow() - timedelta(days=56)
    events = db.execute(select(ProductEvent.name, ProductEvent.created_at).where(ProductEvent.user_id == user.id, ProductEvent.name.in_(_LEARNING_EVENTS), ProductEvent.created_at >= since)).all()
    weeks: dict[date, int] = {}
    monday = today() - timedelta(days=today().weekday())
    for offset in range(7, -1, -1):
        weeks[monday - timedelta(weeks=offset)] = 0
    for _, at in events:
        day = local_day(at)
        start = day - timedelta(days=day.weekday())
        if start in weeks:
            weeks[start] += 1
    first_last: dict[str, list[int]] = {}
    for a in attempts:
        first_last.setdefault(a.skill_key, []).append(a.score)
    statuses = dict(db.execute(select(Application.status, func.count()).where(Application.user_id == user.id).group_by(Application.status)).all())
    return {
        "streak": _streak(db, user.id),
        "skills": sorted(
            (
                {
                    "skill": s.skill_key, "name": SKILL_BY_KEY[s.skill_key].name, "claimed": s.claimed_level, "assessed": s.assessed_level,
                    "status": "assessed" if s.assessed_level is not None else "evidence" if s.evidence or s.skill_key in shown else "claimed",
                    "level_name": LEVELS[s.assessed_level if s.assessed_level is not None else s.claimed_level],
                }
                for s in skills
            ),
            key=lambda r: ({"assessed": 0, "evidence": 1, "claimed": 2}[r["status"]], -(r["assessed"] or r["claimed"])),
        ),
        "assessments": [{"skill": a.skill_key, "name": SKILL_BY_KEY[a.skill_key].name, "score": a.score, "at": a.created_at} for a in attempts],
        "improvement": [{"skill": k, "name": SKILL_BY_KEY[k].name, "first": v[0], "latest": v[-1], "attempts": len(v)} for k, v in first_last.items() if len(v) > 1],
        "interviews": [{"id": s.id, "mode": s.mode, "score": s.overall_score, "at": s.finished_at, "dimensions": s.report["dimensions"]} for s in interviews],
        "activity": [{"week": w, "count": n} for w, n in weeks.items()],
        "plan": {"progress": plan["progress"], "done": plan["lessons_done"], "total": plan["lessons_total"], "phases": [{"name": p["name"], "status": p["status"]} for p in plan["phases"]]} if plan else None,
        "applications": statuses,
        "note": "Activity and scores show practice. They are not a sign of whether you will be hired.",
    }


class ResumeCompare(BaseModel):
    document_id: str
    job_id: str


@router.post("/resume-lab", dependencies=[limit("resume-lab", 60, 3600)])
def compare_resume(body: ResumeCompare, db: Db, user: CurrentUser) -> dict:
    """Compare a resume with one job. The uploaded file is never changed."""
    document = owned(db.get(UploadedDocument, body.document_id), user)
    job = load_job(db, body.job_id)
    if not job.requirements:
        raise HTTPException(422, "This listing does not name enough skills to compare with.")
    report = compare(document.text, job)
    row = ResumeEvaluation(user_id=user.id, document_id=document.id, job_id=job.id, score=report["score"], report=report)
    db.add(row)
    db.commit()
    return {"id": row.id, "job": job_card(job), "filename": document.filename, "report": report}


@router.get("/resume-lab")
def list_resume_reports(db: Db, user: CurrentUser) -> list[dict]:
    rows = db.scalars(select(ResumeEvaluation).where(ResumeEvaluation.user_id == user.id).order_by(ResumeEvaluation.created_at.desc()).limit(20)).all()
    jobs = {j.id: j for j in db.scalars(select(JobListing).where(JobListing.id.in_([r.job_id for r in rows])))}
    return [{"id": r.id, "score": r.score, "at": r.created_at, "job": {"id": r.job_id, "title": jobs[r.job_id].title, "company": jobs[r.job_id].company.name}} for r in rows]


@router.get("/export", dependencies=[limit("export", 5, 3600)])
def export_data(db: Db, user: CurrentUser) -> dict[str, Any]:
    """Everything stored about you, in one readable file."""
    documents = db.scalars(select(UploadedDocument).where(UploadedDocument.user_id == user.id)).all()
    interviews = db.scalars(select(InterviewSession).where(InterviewSession.user_id == user.id)).all()
    return {
        "exported_at": utcnow(), "account": {"name": user.name, "email": user.email, "created_at": user.created_at}, "profile": read_profile(user, db),
        "documents": [{"filename": d.filename, "uploaded_at": d.created_at, "text": d.text} for d in documents], "progress": progress(db, user),
        "applications": list_applications(db, user),
        "interviews": [
            {"mode": s.mode, "role": ROLE_BY_KEY[s.role_key].title, "started_at": s.started_at, "score": s.overall_score,
             "answers": [{"question": q.prompt, "answer": q.response.answer, "code": q.response.code} for q in s.questions if q.response]}
            for s in interviews
        ],
    }
