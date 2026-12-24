"""Builds and adapts the learning plan from real gaps.

A plan is a versioned list of modules. Progress is stored per lesson key, outside the plan, so building a new
version never loses completed work.
"""

from dataclasses import dataclass, field

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from app.data.lessons import LESSONS
from app.data.quizzes import QUIZZES
from app.data.skills import SKILL_BY_KEY
from app.db.models import (
    AssessmentAttempt,
    CurriculumModule,
    CurriculumPlan,
    InterviewEvaluation,
    InterviewQuestion,
    InterviewResponse,
    InterviewSession,
    Lesson,
    LessonProgress,
    TargetRole,
)
from app.modules.learning.estimator import skill_hours
from app.modules.learning.gaps import analyse
from app.modules.matching.service import load_candidate

PHASES = {1: "Foundations", 2: "Core skills", 3: "Production skills", 4: "Advanced topics", 5: "Interview preparation"}
MAX_CORE_MODULES = 9
MAX_COMPANY_MODULES = 4
PASS_SCORE = 80
WEAK_SCORE = 60
WEAK_INTERVIEW_SCORE = 50


@dataclass
class ModulePlan:
    skill: str
    phase: int
    track: str
    priority: float
    level: int
    needed: int
    why: str
    companies: list[str] = field(default_factory=list)
    head_start: bool = False
    needs_revision: bool = False


@dataclass
class Signals:
    """Performance that changes learning priorities."""

    weak: dict[str, str] = field(default_factory=dict)  # skill -> reason
    repeated: set[str] = field(default_factory=set)  # failed at least twice in a row


def performance_signals(db: Session, user_id: str) -> Signals:
    signals = Signals()
    attempts: dict[str, list[AssessmentAttempt]] = {}
    for attempt in db.scalars(select(AssessmentAttempt).where(AssessmentAttempt.user_id == user_id).order_by(AssessmentAttempt.created_at.desc())):
        attempts.setdefault(attempt.skill_key, []).append(attempt)
    for skill, history in attempts.items():
        if history[0].score < WEAK_SCORE:
            signals.weak[skill] = f"Your last {SKILL_BY_KEY[skill].inline} check scored {history[0].score} percent"
            if len(history) > 1 and history[1].score < WEAK_SCORE:
                signals.repeated.add(skill)
    for skill, scores in interview_scores(db, user_id).items():
        recent = scores[:3]
        if len(recent) >= 2 and sum(recent) / len(recent) < WEAK_INTERVIEW_SCORE:
            reason = f"Your recent {SKILL_BY_KEY[skill].inline} interview answers averaged {round(sum(recent) / len(recent))} percent"
            signals.weak[skill] = f"{signals.weak[skill]}, and {reason[0].lower()}{reason[1:]}" if skill in signals.weak else reason
    return signals


def interview_scores(db: Session, user_id: str) -> dict[str, list[int]]:
    """Scores per skill from completed interviews, newest first."""
    rows = db.execute(
        select(InterviewQuestion.skill_key, InterviewEvaluation.score)
        .join(InterviewResponse, InterviewResponse.question_id == InterviewQuestion.id)
        .join(InterviewEvaluation, InterviewEvaluation.response_id == InterviewResponse.id)
        .join(InterviewSession, InterviewSession.id == InterviewQuestion.session_id)
        .where(InterviewSession.user_id == user_id, InterviewSession.status == "completed", InterviewQuestion.skill_key != "")
        .order_by(InterviewEvaluation.id.desc())
    )
    scores: dict[str, list[int]] = {}
    for skill, score in rows:
        if skill in SKILL_BY_KEY:
            scores.setdefault(skill, []).append(score)
    return scores


def design_modules(report: dict, levels: dict[str, int], signals: Signals) -> list[ModulePlan]:
    """Choose, enrich and order modules. Pure, so it can be tested without a database."""
    chosen: dict[str, ModulePlan] = {}
    many_jobs = len(report["jobs"]) >= 2
    company_count = 0
    for row in report["missing"] + report["improve"]:
        skill = SKILL_BY_KEY[row["skill"]]
        companies = list(dict.fromkeys(j["company"] for j in row["jobs"]))
        # Shared demand belongs to the core path; a need of a single employer goes on the company path.
        company_only = many_jobs and row["required_count"] == 1 and not row["is_fundamental"] and not row["from_baseline"]
        if company_only:
            if company_count >= MAX_COMPANY_MODULES:
                continue
            company_count += 1
        elif len(chosen) - company_count >= MAX_CORE_MODULES:
            continue
        chosen[skill.key] = ModulePlan(
            skill.key, skill.stage, "company" if company_only else "core", row["priority"], row["level"], row["needed"], row["why"],
            companies[:4], bool(row["head_start"]),
        )
    for key, reason in signals.weak.items():
        if key == "communication":
            continue  # handled by the interview preparation phase
        module = chosen.get(key)
        if module is None:
            level = levels.get(key, 0)
            module = chosen[key] = ModulePlan(key, SKILL_BY_KEY[key].stage, "core", 1.0, min(level, 1), 2, "")
        module.needs_revision = True
        module.priority += 1.0
        module.why = f"{reason}, so this moved up your plan. {module.why}".strip()
    _add_prerequisites(chosen, levels, signals)
    ordered = _order(chosen)
    ordered.append(ModulePlan("communication", 5, "core", 0.5, levels.get("communication", 0), 2, "Practising clear stories helps in every interview, whatever the role."))
    return ordered


def _add_prerequisites(chosen: dict[str, ModulePlan], levels: dict[str, int], signals: Signals) -> None:
    queue = list(chosen)
    while queue:
        key = queue.pop()
        for parent in SKILL_BY_KEY[key].needs:
            struggling = key in signals.repeated and levels.get(parent, 0) < 3
            if parent in chosen or (levels.get(parent, 0) > 0 and not struggling):
                continue
            why = (
                f"You found {SKILL_BY_KEY[key].inline} difficult twice, so this refreshes what it builds on."
                if struggling
                else f"You need the basics of this before {SKILL_BY_KEY[key].inline}."
            )
            level = levels.get(parent, 0)
            chosen[parent] = ModulePlan(parent, SKILL_BY_KEY[parent].stage, "core", chosen[key].priority, min(level, 1), 1 if level == 0 else 2, why)
            queue.append(parent)


def _order(chosen: dict[str, ModulePlan]) -> list[ModulePlan]:
    """Topological order: prerequisites first, then phase, then priority."""
    placed: list[ModulePlan] = []
    done: set[str] = set()
    remaining = dict(chosen)
    while remaining:
        ready = [m for m in remaining.values() if not any(p in remaining for p in SKILL_BY_KEY[m.skill].needs)]
        best = min(ready or remaining.values(), key=lambda m: (m.phase, m.track != "core", -m.priority, m.skill))
        # A module never sits in an earlier phase than something it depends on.
        best.phase = max([best.phase, *(m.phase for m in placed if m.skill in SKILL_BY_KEY[best.skill].needs)])
        placed.append(best)
        done.add(best.skill)
        del remaining[best.skill]
    return sorted(placed, key=lambda m: m.phase)  # stable, so prerequisite order is kept inside a phase


def lessons_for(module: ModulePlan) -> list[dict]:
    skill = SKILL_BY_KEY[module.skill]
    content = LESSONS.get(module.skill)
    low, high = skill_hours(module.skill, module.level, module.needed, module.head_start)
    study = max(45, min(360, int((low + high) / 2 * 60 * 0.45)))
    rows = [
        {"kind": "learn", "title": f"Understand {skill.inline}", "minutes": study},
        {"kind": "practise", "title": f"Practise {skill.inline}", "minutes": max(45, min(300, int(study * 0.8)))},
    ]
    if module.needs_revision:
        rows.insert(0, {"kind": "revise", "title": f"Revisit {skill.inline}", "minutes": 40})
    if content and content.project and module.needed >= 2:
        rows.append({"kind": "build", "title": f"Build something with {skill.inline}", "minutes": 360})
    if module.skill in QUIZZES:
        rows.append({"kind": "check", "title": f"Check your {skill.inline}", "minutes": 15})
    for row in rows:
        row["key"] = f"{module.skill}:{row['kind']}"
    return rows


def active_plan(db: Session, user_id: str) -> CurriculumPlan | None:
    return db.scalar(
        select(CurriculumPlan)
        .where(CurriculumPlan.user_id == user_id, CurriculumPlan.active.is_(True))
        .options(selectinload(CurriculumPlan.modules).selectinload(CurriculumModule.lessons))
        .order_by(CurriculumPlan.version.desc())
    )


def generate_plan(db: Session, user_id: str, reason: str) -> CurriculumPlan:
    """Create a new plan version from the current gaps, unless nothing would change."""
    role = db.scalar(select(TargetRole).where(TargetRole.user_id == user_id).order_by(TargetRole.is_primary.desc(), TargetRole.id))
    if role is None:
        raise ValueError("Choose a target role first.")
    report = analyse(db, user_id)
    levels = {k: s.level for k, s in load_candidate(db, user_id).skills.items()}
    modules = design_modules(report, levels, performance_signals(db, user_id))
    current = active_plan(db, user_id)
    if current and current.role_key == role.role_key and _shape(current) == [(m.skill, m.needs_revision, m.needed, m.track) for m in modules]:
        return current
    version = (db.scalar(select(func.max(CurriculumPlan.version)).where(CurriculumPlan.user_id == user_id)) or 0) + 1
    db.execute(update(CurriculumPlan).where(CurriculumPlan.user_id == user_id).values(active=False))
    plan = CurriculumPlan(
        user_id=user_id, version=version, role_key=role.role_key, reason=reason[:300],
        basis={"kind": report["basis"], "jobs": report["jobs"]},
    )
    for position, module in enumerate(modules):
        low, high = skill_hours(module.skill, module.level, module.needed, module.head_start)
        row = CurriculumModule(
            position=position, phase=module.phase, skill_key=module.skill, track=module.track, priority=module.priority,
            target_level=module.needed, hours_low=low, hours_high=high, why=module.why, companies=module.companies, needs_revision=module.needs_revision,
        )
        row.lessons = [
            Lesson(position=i, lesson_key=item["key"], kind=item["kind"], title=item["title"], minutes=item["minutes"])
            for i, item in enumerate(lessons_for(module))
        ]
        plan.modules.append(row)
        if module.needs_revision:
            _reopen_revision(db, user_id, module.skill)
    db.add(plan)
    db.commit()
    return active_plan(db, user_id)


def _shape(plan: CurriculumPlan) -> list[tuple]:
    return [(m.skill_key, m.needs_revision, m.target_level, m.track) for m in plan.modules]


def _reopen_revision(db: Session, user_id: str, skill: str) -> None:
    """A new weakness asks for a new revision session, even if an older one was finished."""
    progress = db.get(LessonProgress, (user_id, f"{skill}:revise"))
    if progress:
        db.delete(progress)


def adapt_plan(db: Session, user_id: str, reason: str) -> CurriculumPlan | None:
    """Refresh an existing plan after new evidence. People without a plan are left alone."""
    return generate_plan(db, user_id, reason) if active_plan(db, user_id) else None


def plan_view(db: Session, user_id: str, plan: CurriculumPlan) -> dict:
    progress = {p.lesson_key: p for p in db.scalars(select(LessonProgress).where(LessonProgress.user_id == user_id))}
    best: dict[str, AssessmentAttempt] = {}
    for attempt in db.scalars(select(AssessmentAttempt).where(AssessmentAttempt.user_id == user_id).order_by(AssessmentAttempt.created_at)):
        best[attempt.skill_key] = attempt  # the latest attempt is what counts
    modules, total, done = [], 0, 0
    for module in plan.modules:
        attempt = best.get(module.skill_key)
        lessons = []
        for lesson in module.lessons:
            state = progress.get(lesson.lesson_key)
            finished = bool(attempt and attempt.score >= PASS_SCORE) if lesson.kind == "check" else bool(state and state.status == "done")
            total += 1
            done += finished
            lessons.append({"key": lesson.lesson_key, "kind": lesson.kind, "title": lesson.title, "minutes": lesson.minutes, "done": finished})
        has_check = module.skill_key in QUIZZES
        all_done = all(item["done"] for item in lessons)
        mastered = bool(attempt and attempt.score >= PASS_SCORE)
        status = (
            "mastered" if mastered and all_done
            else "completed" if all_done and not has_check  # finished, but nothing has tested it
            else "needs_revision" if module.needs_revision and not mastered
            else "in_progress" if any(item["done"] for item in lessons)
            else "not_started"
        )
        modules.append(
            {
                "skill": module.skill_key, "name": SKILL_BY_KEY[module.skill_key].name, "phase": module.phase, "track": module.track,
                "why": module.why, "companies": module.companies, "hours_low": module.hours_low, "hours_high": module.hours_high,
                "target_level": module.target_level, "status": status, "has_check": has_check, "has_lesson": module.skill_key in LESSONS,
                "last_score": attempt.score if attempt else None, "lessons": lessons,
            }
        )
    current = next((m for m in modules if m["status"] == "needs_revision"), None) or next(
        (m for m in modules if m["status"] in ("in_progress", "not_started")), None
    )
    next_lesson = next((item for item in current["lessons"] if not item["done"]), None) if current else None
    phases = []
    for number, name in PHASES.items():
        inside = [m for m in modules if m["phase"] == number]
        if inside:
            finished = all(m["status"] in ("mastered", "completed") for m in inside)
            is_current = bool(current and current["phase"] == number)
            phases.append({"number": number, "name": name, "modules": inside, "status": "done" if finished else "current" if is_current else "upcoming"})
    return {
        "id": plan.id, "version": plan.version, "role": plan.role_key, "reason": plan.reason, "basis": plan.basis, "created_at": plan.created_at,
        "progress": round(100 * done / total) if total else 0, "lessons_done": done, "lessons_total": total,
        "hours_low": round(sum(m["hours_low"] for m in modules)), "hours_high": round(sum(m["hours_high"] for m in modules)),
        "current": {"skill": current["skill"], "name": current["name"], "phase": current["phase"], "why": current["why"], "lesson": next_lesson} if current else None,
        "phases": phases,
    }
