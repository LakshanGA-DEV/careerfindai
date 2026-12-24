"""Reads skills and structure from resume text. Everything found is a suggestion until the person confirms it."""

import re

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


def analyse_resume(text: str) -> dict:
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
        "periods": _periods(sections),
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
            title = re.split(r"\s[|–—]\s|\s{2,}|\(", _DATE_RANGE.sub("", line))[0].strip(" -:|,")
            if len(title) > 2:
                projects.append({"title": title[:120], "description": ""})
                continue
        if projects:
            projects[-1]["description"] = (projects[-1]["description"] + " " + line.lstrip("•●▪*◦‣-– ")).strip()[:900]
    for project in projects:
        project["skills"] = sorted(find_skills(f"{project['title']} {project['description']}"))
    return projects


def _periods(sections: dict[str, list[str]]) -> list[dict]:
    """Lines with dates from work sections, offered for confirmation. Durations are left for the person to check."""
    rows = []
    for name, kind in (("experience", "professional"), ("internships", "internship")):
        for line in sections.get(name, []):
            if match := _DATE_RANGE.search(line):
                is_intern = kind == "internship" or re.search(r"\bintern", line, re.I)
                rows.append({"kind": "internship" if is_intern else kind, "text": line[:160], "dates": match.group(0)})
    return rows[:10]
