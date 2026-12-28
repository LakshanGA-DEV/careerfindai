import hashlib
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response as RawResponse
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, Db, limit, owned, track
from app.api.routes.catalog import EXPERIENCE
from app.core.config import get_settings
from app.data.places import CITIES, COUNTRY_NAMES, CURRENCY_BY_COUNTRY
from app.data.roles import ROLE_BY_KEY
from app.data.skills import LEVELS, SKILL_BY_KEY
from app.db.base import utcnow
from app.db.models import (
    CandidatePreferences,
    CandidateProfile,
    CandidateSkill,
    Experience,
    Project,
    SkillEvidence,
    TargetRole,
    UploadedDocument,
    User,
)
from app.integrations.github.client import GitHubError, fetch_repositories, parse_username
from app.modules.learning.curriculum import adapt_plan
from app.modules.matching.engine import relevant_years
from app.modules.matching.service import load_candidate, touch_profile
from app.modules.profiles import documents
from app.modules.profiles.resume import analyse_resume

router = APIRouter(prefix="/profile", tags=["profile"])

_YEARS = {e["key"]: e["years"] for e in EXPERIENCE}
Level = Annotated[int, Field(ge=1, le=4)]


def _http_url(value: str) -> str:
    value = value.strip()
    if value and not value.startswith(("https://", "http://")):
        value = f"https://{value}"
    if len(value) > 300 or any(c in value for c in " <>\"'"):
        raise ValueError("Enter a valid link")
    return value


class SkillIn(BaseModel):
    skill: str
    level: Level = 1

    @field_validator("skill")
    @classmethod
    def _known(cls, value: str) -> str:
        if value not in SKILL_BY_KEY:
            raise ValueError("Unknown skill")
        return value


class QuickStart(BaseModel):
    """The three answers that are enough to get useful results."""

    role: str
    experience: str
    skills: list[SkillIn] = Field(min_length=1, max_length=60)
    country: str = ""

    @model_validator(mode="after")
    def _check(self) -> "QuickStart":
        if self.role not in ROLE_BY_KEY:
            raise ValueError("Choose a role from the list")
        if self.experience not in _YEARS:
            raise ValueError("Choose an experience level from the list")
        if self.country and self.country not in COUNTRY_NAMES:
            raise ValueError("Choose a country from the list")
        return self


class ProfileUpdate(BaseModel):
    roles: list[str] = Field(min_length=1, max_length=4)
    experience: str
    years_total: float = Field(ge=0, le=60)
    years_relevant: float = Field(ge=0, le=60)
    current_field: str = Field(default="", max_length=80)
    github_url: str = ""
    portfolio_url: str = ""
    linkedin_url: str = ""

    _links = field_validator("github_url", "portfolio_url", "linkedin_url")(_http_url)

    @model_validator(mode="after")
    def _check(self) -> "ProfileUpdate":
        if any(r not in ROLE_BY_KEY for r in self.roles) or len(set(self.roles)) != len(self.roles):
            raise ValueError("Choose roles from the list")
        if self.experience not in _YEARS:
            raise ValueError("Choose an experience level from the list")
        if self.years_relevant > self.years_total:
            raise ValueError("Relevant years cannot be more than total years")
        return self


class PreferencesUpdate(BaseModel):
    country: str = ""
    cities: list[str] = Field(default=[], max_length=10)
    work_countries: list[str] = Field(default=[], max_length=20)
    arrangements: list[Literal["remote", "hybrid", "onsite"]] = []
    salary_min: float | None = Field(default=None, gt=0, lt=1e10)
    minutes_per_day: int = Field(default=60, ge=15, le=480)
    study_days: list[Annotated[int, Field(ge=0, le=6)]] = Field(min_length=1, max_length=7)
    preferred_time: Literal["morning", "afternoon", "evening", "night"] = "evening"
    revision_day: Annotated[int, Field(ge=0, le=6)] | None = None
    target_date: date | None = None
    blocked_dates: list[date] = Field(default=[], max_length=120)

    @model_validator(mode="after")
    def _check(self) -> "PreferencesUpdate":
        codes = [c for c in (self.country, *self.work_countries) if c]
        if any(c not in COUNTRY_NAMES for c in codes) or any(c not in CITIES for c in self.cities):
            raise ValueError("Choose places from the list")
        if self.revision_day not in self.study_days:
            self.revision_day = None
        return self


class ExperienceIn(BaseModel):
    kind: Literal["professional", "internship", "freelance", "academic", "open_source"]
    title: str = Field(min_length=1, max_length=120)
    organisation: str = Field(default="", max_length=120)
    months: int = Field(ge=1, le=720)
    relevant: bool = True
    production: bool = False


class ProjectIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)
    url: str = ""
    kind: Literal["personal", "academic", "open_source", "professional"] = "personal"
    skills: list[str] = Field(default=[], max_length=30)

    _link = field_validator("url")(_http_url)

    @field_validator("skills")
    @classmethod
    def _known(cls, value: list[str]) -> list[str]:
        if any(k not in SKILL_BY_KEY for k in value):
            raise ValueError("Unknown skill")
        return list(dict.fromkeys(value))


def _rows(db: Db, user: User) -> tuple[CandidateProfile, CandidatePreferences]:
    return db.get(CandidateProfile, user.id), db.get(CandidatePreferences, user.id)


def _set_roles(db: Db, user: User, roles: list[str]) -> None:
    db.execute(delete(TargetRole).where(TargetRole.user_id == user.id))
    for index, key in enumerate(roles):
        db.add(TargetRole(user_id=user.id, role_key=key, is_primary=index == 0))


def _upsert_skill(db: Db, user: User, key: str, level: int, source: str) -> CandidateSkill:
    row = db.scalar(select(CandidateSkill).where(CandidateSkill.user_id == user.id, CandidateSkill.skill_key == key))
    if row is None:
        row = CandidateSkill(user_id=user.id, skill_key=key, claimed_level=level, source=source)
        db.add(row)
        db.flush()
    else:
        row.claimed_level = level
    return row


def completeness(profile: CandidateProfile, preferences: CandidatePreferences, roles: list, skills: list, projects: list, experiences: list) -> dict:
    items = [
        ("Target role", bool(roles), 20, "/profile"),
        ("At least 3 skills", len(skills) >= 3, 25, "/profile"),
        ("Country", bool(preferences.country), 10, "/settings"),
        ("Work style", bool(preferences.arrangements), 10, "/settings"),
        ("A project or experience", bool(projects or experiences), 20, "/profile"),
        ("One checked skill", any(s.assessed_level is not None for s in skills), 15, "/learn"),
    ]
    missing = [{"name": n, "link": link} for n, ok, _, link in items if not ok]
    return {"percent": sum(w for _, ok, w, _ in items if ok), "missing": missing}


@router.get("")
def read_profile(user: CurrentUser, db: Db) -> dict:
    profile, preferences = _rows(db, user)
    roles = db.scalars(select(TargetRole).where(TargetRole.user_id == user.id).order_by(TargetRole.is_primary.desc(), TargetRole.id)).all()
    skills = db.scalars(select(CandidateSkill).where(CandidateSkill.user_id == user.id).options(selectinload(CandidateSkill.evidence))).all()
    projects = db.scalars(select(Project).where(Project.user_id == user.id).order_by(Project.created_at.desc())).all()
    experiences = db.scalars(select(Experience).where(Experience.user_id == user.id)).all()
    proven = {k for p in projects for k in p.skills}
    return {
        "name": user.name,
        "roles": [{"key": r.role_key, "title": ROLE_BY_KEY[r.role_key].title} for r in roles],
        "experience": profile.experience_category,
        "years_total": profile.years_total,
        "years_relevant": profile.years_relevant,
        "counted_years": relevant_years(load_candidate(db, user.id)),
        "current_field": profile.current_field,
        "github_url": profile.github_url, "portfolio_url": profile.portfolio_url, "linkedin_url": profile.linkedin_url,
        "skills": [
            {
                "skill": s.skill_key, "name": SKILL_BY_KEY[s.skill_key].name, "category": SKILL_BY_KEY[s.skill_key].category,
                "claimed": s.claimed_level, "claimed_name": LEVELS[s.claimed_level],
                "assessed": s.assessed_level, "assessed_name": None if s.assessed_level is None else LEVELS[s.assessed_level] if s.assessed_level else "Not yet at beginner",
                "source": s.source, "in_project": s.skill_key in proven,
                "evidence": [{"id": e.id, "kind": e.kind, "detail": e.detail, "reference": e.reference} for e in s.evidence],
            }
            for s in sorted(skills, key=lambda s: (-(s.assessed_level or 0), -s.claimed_level, s.skill_key))
        ],
        "projects": [{"id": p.id, "title": p.title, "description": p.description, "url": p.url, "kind": p.kind, "skills": p.skills} for p in projects],
        "experiences": [
            {"id": e.id, "kind": e.kind, "title": e.title, "organisation": e.organisation, "months": e.months, "relevant": e.relevant, "production": e.production}
            for e in experiences
        ],
        "preferences": {
            "country": preferences.country, "cities": preferences.cities, "work_countries": preferences.work_countries, "arrangements": preferences.arrangements,
            "salary_min": preferences.salary_min, "salary_currency": preferences.salary_currency, "minutes_per_day": preferences.minutes_per_day,
            "study_days": preferences.study_days, "preferred_time": preferences.preferred_time, "revision_day": preferences.revision_day,
            "target_date": preferences.target_date, "blocked_dates": preferences.blocked_dates,
        },
        "completeness": completeness(profile, preferences, roles, skills, projects, experiences),
        "resume_consent": user.resume_consent_at is not None,
        "github_consent": user.github_consent_at is not None,
    }


@router.post("/quick-start", status_code=204)
def quick_start(body: QuickStart, user: CurrentUser, db: Db) -> None:
    """Create a usable profile from role, experience and skills. Existing extra skills are kept."""
    profile, preferences = _rows(db, user)
    others = [r for r in db.scalars(select(TargetRole.role_key).where(TargetRole.user_id == user.id)) if r != body.role]
    _set_roles(db, user, [body.role, *others][:4])
    if profile.experience_category != body.experience or profile.years_total == 0:
        profile.experience_category = body.experience
        profile.years_total = profile.years_relevant = _YEARS[body.experience]
    for item in body.skills:
        _upsert_skill(db, user, item.skill, item.level, "manual")
    if body.country:
        preferences.country = body.country
        preferences.work_countries = preferences.work_countries or [body.country]
        preferences.salary_currency = CURRENCY_BY_COUNTRY.get(body.country, "")
    touch_profile(db, user.id)
    track(db, user.id, "profile_completed")
    db.commit()


@router.put("", status_code=204)
def update_profile(body: ProfileUpdate, user: CurrentUser, db: Db) -> None:
    profile, _ = _rows(db, user)
    _set_roles(db, user, body.roles)
    profile.experience_category = body.experience
    profile.years_total, profile.years_relevant = body.years_total, body.years_relevant
    profile.current_field = body.current_field.strip()
    profile.github_url, profile.portfolio_url, profile.linkedin_url = body.github_url, body.portfolio_url, body.linkedin_url
    touch_profile(db, user.id)
    db.commit()
    adapt_plan(db, user.id, "You changed your target role or experience.")


@router.put("/preferences", status_code=204)
def update_preferences(body: PreferencesUpdate, user: CurrentUser, db: Db) -> None:
    _, preferences = _rows(db, user)
    for name, value in body.model_dump(exclude={"blocked_dates"}).items():
        setattr(preferences, name, value)
    preferences.blocked_dates = sorted({d.isoformat() for d in body.blocked_dates})
    if body.country and body.country not in preferences.work_countries:
        preferences.work_countries = [body.country, *preferences.work_countries]
    preferences.salary_currency = CURRENCY_BY_COUNTRY.get(body.country, "")
    touch_profile(db, user.id)
    db.commit()


@router.put("/skills/{skill}", status_code=204)
def set_skill(skill: str, body: SkillIn, user: CurrentUser, db: Db) -> None:
    if skill != body.skill:
        raise HTTPException(400, "The skill in the address and the request do not match.")
    _upsert_skill(db, user, skill, body.level, "manual")
    touch_profile(db, user.id)
    db.commit()


@router.delete("/skills/{skill}", status_code=204)
def remove_skill(skill: str, user: CurrentUser, db: Db) -> None:
    db.execute(delete(CandidateSkill).where(CandidateSkill.user_id == user.id, CandidateSkill.skill_key == skill))
    touch_profile(db, user.id)
    db.commit()


@router.post("/projects", status_code=201)
def add_project(body: ProjectIn, user: CurrentUser, db: Db) -> dict:
    project = Project(user_id=user.id, **body.model_dump())
    db.add(project)
    touch_profile(db, user.id)
    db.commit()
    return {"id": project.id}


@router.put("/projects/{project_id}", status_code=204)
def edit_project(project_id: str, body: ProjectIn, user: CurrentUser, db: Db) -> None:
    project = owned(db.get(Project, project_id), user)
    for name, value in body.model_dump().items():
        setattr(project, name, value)
    touch_profile(db, user.id)
    db.commit()


@router.delete("/projects/{project_id}", status_code=204)
def remove_project(project_id: str, user: CurrentUser, db: Db) -> None:
    db.delete(owned(db.get(Project, project_id), user))
    touch_profile(db, user.id)
    db.commit()


@router.post("/experiences", status_code=201)
def add_experience(body: ExperienceIn, user: CurrentUser, db: Db) -> dict:
    row = Experience(user_id=user.id, **body.model_dump())
    db.add(row)
    if body.kind == "professional":
        _recount_years(db, user)
    touch_profile(db, user.id)
    db.commit()
    return {"id": row.id}


@router.delete("/experiences/{experience_id}", status_code=204)
def remove_experience(experience_id: str, user: CurrentUser, db: Db) -> None:
    row = owned(db.get(Experience, experience_id), user)
    db.delete(row)
    if row.kind == "professional":
        _recount_years(db, user)
    touch_profile(db, user.id)
    db.commit()


def _recount_years(db: Db, user: User) -> None:
    """Professional entries, once added, define the professional totals."""
    db.flush()
    rows = db.scalars(select(Experience).where(Experience.user_id == user.id, Experience.kind == "professional")).all()
    profile = db.get(CandidateProfile, user.id)
    profile.years_total = round(sum(r.months for r in rows) / 12, 2)
    profile.years_relevant = round(sum(r.months for r in rows if r.relevant) / 12, 2)


# --- Documents ------------------------------------------------------------------------------------------------


class ConfirmExtraction(BaseModel):
    skills: list[SkillIn] = Field(max_length=100)
    projects: list[ProjectIn] = Field(default=[], max_length=10)
    experiences: list[ExperienceIn] = Field(default=[], max_length=10)


def _document_out(row: UploadedDocument) -> dict:
    return {
        "id": row.id, "filename": row.filename, "size": row.size_bytes, "status": row.status, "uploaded_at": row.created_at,
        "confirmed": row.confirmed_at is not None, "extraction": row.extraction,
    }


@router.get("/documents")
def list_documents(user: CurrentUser, db: Db) -> list[dict]:
    rows = db.scalars(select(UploadedDocument).where(UploadedDocument.user_id == user.id).order_by(UploadedDocument.created_at.desc()))
    return [_document_out(r) for r in rows]


@router.post("/documents", status_code=201, dependencies=[limit("upload", 20, 3600)])
def upload_document(user: CurrentUser, db: Db, file: Annotated[UploadFile, File()], consent: bool = False) -> dict:
    """Read a resume. Nothing is added to the profile until the person confirms it."""
    if not consent and user.resume_consent_at is None:
        raise HTTPException(400, "Please agree to your document being processed first.")
    maximum = get_settings().max_upload_mb * 1024 * 1024
    data = file.file.read(maximum + 1)
    if len(data) > maximum:
        raise HTTPException(413, f"Please upload a file smaller than {get_settings().max_upload_mb} MB.")
    digest = hashlib.sha256(data).hexdigest()
    known = db.scalar(select(UploadedDocument).where(UploadedDocument.user_id == user.id, UploadedDocument.sha256 == digest))
    if known:
        return _document_out(known)
    try:
        media_type = documents.detect_type(data)
        text = documents.extract_text(data, media_type)
    except documents.DocumentError as error:
        raise HTTPException(422, str(error)) from error
    user.resume_consent_at = user.resume_consent_at or utcnow()
    row = UploadedDocument(
        user_id=user.id, filename=documents.safe_filename(file.filename or "document"), media_type=media_type, size_bytes=len(data), sha256=digest,
        storage_key=documents.store(data), status="read", text=text, extraction=analyse_resume(text),
    )
    db.add(row)
    track(db, user.id, "resume_uploaded")
    db.commit()
    return _document_out(row)


@router.post("/documents/{document_id}/confirm", status_code=204)
def confirm_extraction(document_id: str, body: ConfirmExtraction, user: CurrentUser, db: Db) -> None:
    """Add only what the person kept. Existing skill levels are never overwritten."""
    row = owned(db.get(UploadedDocument, document_id), user)
    found = {s["skill"]: s for s in row.extraction.get("skills", [])}
    for item in body.skills:
        current = db.scalar(select(CandidateSkill).where(CandidateSkill.user_id == user.id, CandidateSkill.skill_key == item.skill))
        skill = current or _upsert_skill(db, user, item.skill, item.level, "resume")
        source = found.get(item.skill)
        if source and source.get("used_in_work") and not any(e.kind == "resume" and e.reference == row.id for e in skill.evidence):
            skill.evidence.append(SkillEvidence(kind="resume", detail=source["context"][:400], reference=row.id))
    titles = {t.lower() for t in db.scalars(select(Project.title).where(Project.user_id == user.id))}
    for project in body.projects:
        if project.title.lower() not in titles:
            db.add(Project(user_id=user.id, **project.model_dump()))
    known = {(e.title.lower(), e.organisation.lower()) for e in db.scalars(select(Experience).where(Experience.user_id == user.id))}
    fresh = [e for e in body.experiences if (e.title.lower(), e.organisation.lower()) not in known]
    for item in fresh:
        db.add(Experience(user_id=user.id, **item.model_dump()))
    if any(e.kind == "professional" for e in fresh):
        _recount_years(db, user)
    row.confirmed_at = utcnow()
    touch_profile(db, user.id)
    db.commit()


@router.get("/documents/{document_id}/file")
def download_document(document_id: str, user: CurrentUser, db: Db) -> RawResponse:
    row = owned(db.get(UploadedDocument, document_id), user)
    data = documents.read_stored(row.storage_key)
    if data is None:
        raise HTTPException(404, "Not found")
    ascii_name = row.filename.encode("ascii", "replace").decode()
    headers = {"Content-Disposition": f'attachment; filename="{ascii_name}"', "Cache-Control": "no-store"}
    return RawResponse(data, media_type=row.media_type, headers=headers)


@router.delete("/documents/{document_id}", status_code=204)
def remove_document(document_id: str, user: CurrentUser, db: Db) -> None:
    row = owned(db.get(UploadedDocument, document_id), user)
    db.delete(row)
    db.commit()
    documents.delete_stored(row.storage_key)


# --- GitHub ---------------------------------------------------------------------------------------------------


class GitHubLookup(BaseModel):
    username: str = Field(min_length=1, max_length=200)
    consent: bool = False


class GitHubImport(BaseModel):
    username: str = Field(min_length=1, max_length=200)
    repositories: list[str] = Field(min_length=1, max_length=20)


@router.post("/github/preview", dependencies=[limit("github", 20, 3600)])
def preview_github(body: GitHubLookup, user: CurrentUser, db: Db) -> dict:
    if not body.consent and user.github_consent_at is None:
        raise HTTPException(400, "Please agree to your public GitHub data being read first.")
    try:
        username = parse_username(body.username)
        repositories = fetch_repositories(username)
    except GitHubError as error:
        raise HTTPException(422, str(error)) from error
    user.github_consent_at = user.github_consent_at or utcnow()
    db.commit()
    return {"username": username, "repositories": repositories, "note": "Only public names, descriptions, topics and main languages are read. Your code is not opened."}


@router.post("/github/import", dependencies=[limit("github", 20, 3600)])
def import_github(body: GitHubImport, user: CurrentUser, db: Db) -> dict:
    if user.github_consent_at is None:
        raise HTTPException(400, "Please agree to your public GitHub data being read first.")
    try:
        username = parse_username(body.username)
        chosen = [r for r in fetch_repositories(username) if r["name"] in body.repositories]
    except GitHubError as error:
        raise HTTPException(422, str(error)) from error
    urls = set(db.scalars(select(Project.url).where(Project.user_id == user.id)))
    added = 0
    for repo in chosen:
        if repo["url"] not in urls:
            db.add(Project(user_id=user.id, title=repo["name"], description=repo["description"], url=repo["url"], kind="personal", skills=repo["skills"]))
            added += 1
        for key in repo["skills"]:
            row = db.scalar(select(CandidateSkill).where(CandidateSkill.user_id == user.id, CandidateSkill.skill_key == key)) or _upsert_skill(db, user, key, 1, "github")
            if not any(e.reference == repo["url"] for e in row.evidence):
                row.evidence.append(SkillEvidence(kind="github", detail=f"Listed on the public repository {repo['name']}", reference=repo["url"]))
    db.get(CandidateProfile, user.id).github_url = f"https://github.com/{username}"
    touch_profile(db, user.id)
    db.commit()
    return {"projects_added": added}
