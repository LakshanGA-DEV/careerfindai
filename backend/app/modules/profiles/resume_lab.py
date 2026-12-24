"""Compares a resume with one job. Suggestions only: the original file is never changed."""

import re

from app.data.skills import IMPLIED, SKILL_BY_KEY
from app.db.models import JobListing
from app.modules.jobs.skill_text import find_skills
from app.modules.profiles.resume import split_sections

_WEAK = re.compile(r"\b(responsible for|worked on|helped( with)?|assisted( in| with)?|involved in|participated in|familiar with|duties included)\b", re.I)
_STRONG = re.compile(r"^(built|created|designed|developed|led|improved|reduced|increased|automated|launched|migrated|implemented|wrote|trained|deployed|optimi[sz]ed|analy[sz]ed|tested|integrated|delivered)\b", re.I)
_STOP = set("the and for with you our are will that this from have your their who what work working team teams role about able into other more such well across using within strong experience years including knowledge skills ability plus must good new help build join company business".split())

METHOD = [
    "Required skill coverage counts for 45 percent, preferred skills for 15, the job title and key words for 15, sections for 15 and formatting for 10.",
    "Skills are found by name, so a skill you describe in other words may be missed.",
    "This does not reproduce any employer's screening software and does not predict its result.",
]


def compare(resume_text: str, job: JobListing) -> dict:
    found = set(find_skills(resume_text))
    shown = found | {child for key in found for child in IMPLIED.get(key, ())}
    required = _requirements(job, "required", shown)
    preferred = _requirements(job, "preferred", shown)
    sections = split_sections(resume_text)
    keywords = _keywords(job, resume_text)
    checks = _section_checks(sections)
    formatting = _format_checks(resume_text)
    title_words = [w for w in re.findall(r"[a-z]+", job.title.lower()) if len(w) > 3 and w not in ("senior", "junior", "intern")]
    title_match = sum(w in resume_text.lower() for w in title_words) / len(title_words) if title_words else 1.0
    parts = [
        ("Required skills", 45, _share(required)),
        ("Preferred skills", 15, _share(preferred)),
        ("Title and key words", 15, 0.5 * title_match + 0.5 * (sum(k["found"] for k in keywords) / len(keywords) if keywords else 1)),
        ("Sections", 15, sum(c["ok"] for c in checks) / len(checks)),
        ("Formatting", 10, sum(c["ok"] for c in formatting) / len(formatting)),
    ]
    known = [(name, weight, share) for name, weight, share in parts if share is not None]
    score = round(100 * sum(w * s for _, w, s in known) / sum(w for _, w, _ in known))
    return {
        "score": score,
        "parts": [{"name": n, "weight": w, "score": None if s is None else round(100 * s)} for n, w, s in parts],
        "required": required, "preferred": preferred, "keywords": keywords, "sections": checks, "formatting": formatting,
        "suggestions": _suggestions(sections, required), "method": METHOD,
    }


def _requirements(job: JobListing, kind: str, shown: set[str]) -> list[dict]:
    rows, groups = [], {}
    for r in job.requirements:
        if r.kind != kind:
            continue
        if r.any_of_group:
            groups.setdefault(r.any_of_group, []).append(r.skill_key)
        else:
            rows.append([r.skill_key])
    return [{"name": " or ".join(SKILL_BY_KEY[k].name for k in keys), "found": any(k in shown for k in keys)} for keys in rows + list(groups.values())]


def _share(rows: list[dict]) -> float | None:
    return sum(r["found"] for r in rows) / len(rows) if rows else None


def _keywords(job: JobListing, resume_text: str) -> list[dict]:
    """Words the job repeats, apart from skills and filler."""
    counts: dict[str, int] = {}
    for word in re.findall(r"[a-z]{5,}", job.description.lower()):
        if word not in _STOP and word not in job.company.name.lower():
            counts[word] = counts.get(word, 0) + 1
    skill_words = {w for s in SKILL_BY_KEY.values() for w in s.name.lower().split()}
    top = [w for w, n in sorted(counts.items(), key=lambda i: (-i[1], i[0])) if n >= 3 and w not in skill_words][:10]
    lowered = resume_text.lower()
    return [{"word": w, "found": w[:6] in lowered} for w in top]


def _section_checks(sections: dict[str, list[str]]) -> list[dict]:
    def has(*names: str) -> bool:
        return any(sections.get(n) for n in names)

    return [
        {"name": "Skills section", "ok": has("skills"), "tip": "Add a short skills section grouped by type."},
        {"name": "Projects or experience", "ok": has("projects", "experience", "internships"), "tip": "Add projects or experience under a clear heading."},
        {"name": "Education", "ok": has("education"), "tip": "Add your education with dates."},
    ]


def _format_checks(text: str) -> list[dict]:
    words = len(text.split())
    return [
        {"name": "Email address", "ok": bool(re.search(r"[\w.+-]+@[\w-]+\.\w+", text)), "tip": "Put your email address in the body of the page, not in a header image."},
        {"name": "Length", "ok": 150 <= words <= 1100, "tip": "Aim for one page early in a career, two at most."},
        {"name": "Readable characters", "ok": len(re.findall(r"[\ufffd\ue000-\uf8ff]", text)) < 5, "tip": "Some symbols could not be read. Replace icons with words."},
        {"name": "Bullet points", "ok": bool(re.search(r"^\s*[•●▪*◦‣\-–]", text, re.M)), "tip": "Use bullet points for achievements."},
    ]


def _suggestions(sections: dict[str, list[str]], required: list[dict]) -> list[dict]:
    rows = []
    for name in ("experience", "projects", "internships"):
        for line in sections.get(name, []):
            clean = line.lstrip("•●▪*◦‣-– ").strip()
            if len(clean) < 25:
                continue
            if match := _WEAK.search(clean):
                rows.append({"kind": "Weak wording", "text": clean[:200], "tip": f"Replace '{match.group(0)}' with what you did, such as built, tested or reduced."})
            elif _STRONG.match(clean) and not re.search(r"\d", clean):
                rows.append({"kind": "Unclear impact", "text": clean[:200], "tip": "Say what changed because of it. Add a number only if you can support it."})
    missing = [r["name"] for r in required if not r["found"]]
    if missing:
        rows.insert(0, {"kind": "Missing skills", "text": ", ".join(missing[:8]), "tip": "If you have used any of these, name them where you used them. Do not add skills you do not have."})
    return rows[:10]
