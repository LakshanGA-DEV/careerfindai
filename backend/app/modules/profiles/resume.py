"""Reads skills and structure from resume text. Everything found is a suggestion until the person confirms it."""

import re
from datetime import date

from app.data.skills import SKILL_BY_KEY
from app.modules.jobs.skill_text import find_skills, snippet

_SECTIONS = {
    "skills": r"(technical |key |core |professional )?(skills?|technologies|tech stack|tools|competenc(y|ies))( (&|and) \w+)?( summary)?",
    "projects": r"(academic |personal |key |technical |selected )?projects?( work| experience)?",
    "experience": r"(work |professional |employment |relevant )?(experience|history|employment)|work",
    "internships": r"internships?( experience)?|industrial training",
    "education": r"education(al)?( background| qualifications?| details)?|academics?",
    "certifications": r"certifi\w+( (&|and) \w+)*|courses|training|licen[cs]es.*",
    "achievements": r"achievements?|awards?( (&|and) \w+)?|honou?rs.*|accomplishments",
    "summary": r"(professional |career )?(summary|objective|profile)|about( me)?",
}
_HEADING = {name: re.compile(rf"^\W*(?:{pattern})\W*$", re.I) for name, pattern in _SECTIONS.items()}
_DATE_RANGE = re.compile(
    r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?,? ?\d{4}|\d{1,2}/\d{4}|\d{4})\s*(?:-|–|—|to|until)\s*"
    r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?,? ?\d{4}|\d{1,2}/\d{4}|\d{4}|present|current|now|ongoing)",
    re.I,
)
_EMPLOYER = re.compile(r"\s*,\s+|\s+[-–—|@]\s+|\s+at\s+")
_NUMBERED = re.compile(r"^\s*(?:project\s*)?\(?\d{1,2}[.):]\s+", re.I)
_CONFIDENCE = {"projects": 0.9, "experience": 0.9, "internships": 0.9, "certifications": 0.75, "skills": 0.7, "summary": 0.5, "other": 0.5, "achievements": 0.6, "education": 0.5}


def split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"other": []}
    current = "other"
    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            continue
        if len(line) < 45 and (name := next((n for n, p in _HEADING.items() if p.match(line)), None)):
            current = name
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def analyse_resume(text: str, today: date | None = None) -> dict:
    sections = split_sections(text)
    skills: dict[str, dict] = {}
    for name, lines in sections.items():
        body = "\n".join(lines)
        for key, span in find_skills(body).items():
            confidence = _CONFIDENCE[name]
            entry = skills.setdefault(key, {"skill": key, "name": SKILL_BY_KEY[key].name, "category": SKILL_BY_KEY[key].category, "confidence": 0.0, "context": "", "sections": []})
            entry["sections"].append(name)
            if confidence > entry["confidence"]:
                entry["confidence"], entry["context"] = confidence, snippet(body, span)
    for entry in skills.values():
        # A skill used in a project or job is better supported than one that is only listed.
        entry["used_in_work"] = bool({"projects", "experience", "internships"} & set(entry["sections"]))
        entry["suggested_level"] = 1  # a mention shows contact with a skill, not how good someone is
    return {
        "skills": sorted(skills.values(), key=lambda s: (-s["confidence"], s["name"])),
        "projects": _projects(sections.get("projects", [])),
        "certifications": [line.lstrip("•*-– ").strip()[:160] for line in sections.get("certifications", [])[:10]],
        "periods": _periods(sections, today or date.today()),
        "sections": [name for name, lines in sections.items() if lines and name != "other"],
    }


def _is_bullet(line: str) -> bool:
    return bool(re.match(r"^[•●▪*◦‣\-–]", line))


def _projects(lines: list[str]) -> list[dict]:
    """Title lines are short, not bullets, and usually followed by bullets or a longer sentence."""
    projects: list[dict] = []
    for index, line in enumerate(lines):
        following = lines[index + 1] if index + 1 < len(lines) else ""
        looks_like_title = not _is_bullet(line) and len(line) < 100 and not line.endswith(".") and (_is_bullet(following) or len(following) > len(line))
        if looks_like_title and len(projects) < 8:
            title = re.split(r"\s[|–—]\s|\s{2,}|\(", _DATE_RANGE.sub("", _NUMBERED.sub("", line)))[0].strip(" -:|,")
            if len(title) > 2:
                projects.append({"title": title[:120], "description": ""})
                continue
        if projects:
            projects[-1]["description"] = (projects[-1]["description"] + " " + line.lstrip("•●▪*◦‣-– ")).strip()[:900]
    for project in projects:
        project["skills"] = sorted(find_skills(f"{project['title']} {project['description']}"))
    return projects


def _periods(sections: dict[str, list[str]], today: date) -> list[dict]:
    """Lines with dates from work sections, offered for confirmation. The person checks the title and the months before they count."""
    rows = []
    for name, kind in (("experience", "professional"), ("internships", "internship")):
        lines = sections.get(name, [])
        for index, line in enumerate(lines):
            if match := _DATE_RANGE.search(line):
                is_intern = kind == "internship" or re.search(r"\bintern", line, re.I)
                title = _DATE_RANGE.sub("", line).lstrip("•●▪*◦‣-– ").strip(" -–—|,()")
                if not title and index:
                    title = lines[index - 1].lstrip("•●▪*◦‣-– ").strip()  # the dates stand on a line of their own
                    is_intern = is_intern or bool(re.search(r"\bintern", title, re.I))
                title, _, organisation = _EMPLOYER.sub("\x1f", title, count=1).partition("\x1f")
                rows.append({
                    "kind": "internship" if is_intern else kind, "text": line[:160], "dates": match.group(0), "title": title.strip()[:120], "organisation": organisation.strip(" -–—|,()")[:120],
                    "months": months_between(match.group(1), match.group(2), today),
                })
    return rows[:10]


_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")


def _month_index(text: str, today: date) -> tuple[int, bool] | None:
    """Months since year 0, and whether the text names a month at all."""
    if re.match(r"present|current|now|ongoing", text, re.I):
        return today.year * 12 + today.month - 1, True
    year = int(re.search(r"\d{4}", text).group())
    if numeric := re.match(r"(\d{1,2})/", text):
        month = int(numeric.group(1))
        return (year * 12 + month - 1, True) if 1 <= month <= 12 else None
    if text[:3].lower() in _MONTHS:
        return year * 12 + _MONTHS.index(text[:3].lower()), True
    return year * 12, False


def months_between(start: str, end: str, today: date) -> int | None:
    """Whole months, both ends included: January to June is six. Only years given: the difference, at least one month."""
    first, last = _month_index(start, today), _month_index(end, today)
    if first is None or last is None:
        return None
    months = last[0] - first[0] + (1 if first[1] and last[1] else 0)
    return max(1, months) if 0 <= months <= 720 else None
