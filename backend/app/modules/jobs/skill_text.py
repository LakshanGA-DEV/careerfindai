"""Finds catalogue skills in text. Shared by job descriptions, resumes and evaluation datasets."""

import re
from functools import lru_cache

from app.data.skills import SKILL_BY_KEY, SKILLS


def _compile(alias: str) -> re.Pattern[str]:
    if alias.startswith("re:"):
        return re.compile(alias[3:])
    flags = 0 if alias.startswith("=") else re.IGNORECASE
    return re.compile(rf"(?<![\w.+#-]){re.escape(alias.removeprefix('='))}(?![\w+#]|-(?!based|like|related|native))", flags)


# Names that are too ambiguous to match by display name alone; their aliases carry the rules.
_ALIAS_ONLY = {"go", "r", "c", "java", "swift", "ruby", "rust", "spring", "excel", "sql", "flask", "rest-api", "git",
               "security", "cloud", "communication", "agile", "ios", "android", "cpp", "csharp", "dotnet", "elasticsearch"}


@lru_cache(maxsize=1)
def _patterns() -> list[tuple[str, list[tuple[str, re.Pattern[str]]]]]:
    compiled = []
    for skill in SKILLS:
        aliases = list(skill.aliases)
        if skill.key not in _ALIAS_ONLY:
            aliases.append(skill.name)
        # The plain lower-case form lets a fast substring test skip most regular expressions.
        compiled.append(
            (skill.key, [("" if a.startswith("re:") else a.removeprefix("=").lower(), _compile(a)) for a in aliases])
        )
    return compiled


def find_skills(text: str, only: set[str] | None = None) -> dict[str, tuple[int, int]]:
    """Map each skill found to the span of its first mention.

    `only` limits the search to known candidates, which makes sentence-level scans of a long text cheap.
    """
    found: dict[str, tuple[int, int]] = {}
    lowered = text.lower()
    for key, patterns in _patterns():
        if only is not None and key not in only:
            continue
        spans = [m.span() for plain, p in patterns if plain in lowered and (m := p.search(text))]
        if spans:
            found[key] = min(spans)
    return found


def resolve_skill(name: str) -> str | None:
    """Resolve something a person typed ("ReactJS", "postgres") to one catalogue key."""
    wanted = name.strip()
    if wanted.lower() in SKILL_BY_KEY:
        return wanted.lower()
    for skill in SKILLS:
        names = [skill.name, *(a.removeprefix("=") for a in skill.aliases if not a.startswith("re:"))]
        if wanted.lower() in (n.lower() for n in names):
            return skill.key
    matches = find_skills(wanted)
    exact = [k for k, (start, end) in matches.items() if end - start == len(wanted)]
    return exact[0] if len(exact) == 1 else None


def snippet(text: str, span: tuple[int, int], width: int = 160) -> str:
    start = max(0, span[0] - width // 2)
    end = min(len(text), span[1] + width // 2)
    piece = re.sub(r"\s+", " ", text[start:end]).strip()
    return ("..." if start else "") + piece + ("..." if end < len(text) else "")
