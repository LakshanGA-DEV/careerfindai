"""Reads public repository metadata after consent. Source code is never downloaded or inspected."""

import re

import httpx

from app.core.config import get_settings
from app.modules.jobs.skill_text import find_skills, resolve_skill

_USERNAME = re.compile(r"^(?:https?://)?(?:www\.)?(?:github\.com/)?([A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)/?$")


class GitHubError(Exception):
    """Shown to the person as written."""


def parse_username(value: str) -> str:
    match = _USERNAME.match(value.strip())
    if not match:
        raise GitHubError("Enter a GitHub username or profile link.")
    return match.group(1)


def fetch_repositories(username: str, transport: httpx.BaseTransport | None = None) -> list[dict]:
    settings = get_settings()
    headers = {"Accept": "application/vnd.github+json", "User-Agent": settings.provider_user_agent}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    try:
        with httpx.Client(timeout=15, transport=transport, headers=headers) as client:
            response = client.get(f"https://api.github.com/users/{username}/repos", params={"per_page": 100, "sort": "pushed", "type": "owner"})
    except httpx.HTTPError as error:
        raise GitHubError("GitHub is not reachable right now. Try again later.") from error
    if response.status_code == 404:
        raise GitHubError("That GitHub account was not found.")
    if response.status_code in (403, 429):
        raise GitHubError("GitHub's request limit was reached. Try again in an hour.")
    if response.status_code != 200:
        raise GitHubError("GitHub could not answer. Try again later.")
    repositories = []
    for repo in response.json():
        if repo.get("fork") or repo.get("archived"):
            continue
        text = " ".join([repo.get("name", "").replace("-", " ").replace("_", " "), repo.get("description") or "", " ".join(repo.get("topics") or [])])
        skills = set(find_skills(text))
        if language := resolve_skill(repo.get("language") or ""):
            skills.add(language)
        repositories.append(
            {"name": repo["name"], "url": repo["html_url"], "description": (repo.get("description") or "")[:300], "language": repo.get("language") or "", "pushed_at": repo.get("pushed_at"), "skills": sorted(skills)}
        )
    return repositories
