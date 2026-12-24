"""Contract every job provider implements, plus a shared HTTP client with safe failure handling."""

import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit

import httpx

from app.core.config import get_settings


class ProviderError(Exception):
    """Base class. `public` is safe to show to people."""

    public = "This job source could not be read."


class ProviderUnavailable(ProviderError):
    public = "This job source is not responding right now."


class ProviderRateLimited(ProviderError):
    public = "This job source asked us to slow down. It will be tried again later."


class ProviderAuthError(ProviderError):
    public = "This job source rejected the configured credentials."


class ProviderNotFound(ProviderError):
    public = "This job board does not exist any more."


class ProviderMalformed(ProviderError):
    public = "This job source returned data in an unexpected format."


class ProviderNotConfigured(ProviderError):
    public = "This job source needs credentials that have not been set."


@dataclass
class RawJob:
    """A listing exactly as a provider describes it, before normalisation."""

    external_id: str
    title: str
    description: str
    source_url: str
    apply_url: str
    company_name: str = ""
    location_text: str = ""
    country_hint: str = ""
    arrangement: str = "unspecified"
    employment_type: str = ""
    description_is_partial: bool = False
    published_at: datetime | None = None
    deadline_at: datetime | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str = ""
    salary_period: str = ""
    salary_kind: str = ""

    def __post_init__(self) -> None:
        """One broken character in one listing must not stop a whole source: databases refuse NUL and half characters."""
        for name, value in vars(self).items():
            if isinstance(value, str):
                setattr(self, name, value.replace("\x00", "").encode("utf-8", "ignore").decode())


@dataclass
class FetchResult:
    jobs: list[RawJob]
    fetched: int
    # True when the response is the full list of open jobs, so anything missing from it has closed.
    complete: bool = True
    skipped: int = 0
    notes: list[str] = field(default_factory=list)


class HttpClient:
    """GET JSON with a timeout, bounded retries and typed errors. Never follows a provider to another host."""

    def __init__(self, transport: httpx.BaseTransport | None = None, sleep: Callable[[float], None] = time.sleep):
        settings = get_settings()
        self._replay = settings.provider_replay_url.rstrip("/")
        self._sleep = sleep
        self._client = httpx.Client(
            timeout=settings.provider_timeout_seconds,
            headers={"User-Agent": settings.provider_user_agent, "Accept": "application/json"},
            follow_redirects=False,
            transport=transport,
        )

    def get_json(self, url: str, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> Any:
        if self._replay:
            parts = urlsplit(url)
            url = f"{self._replay}/{parts.netloc}{parts.path}"
        last_error: ProviderError = ProviderUnavailable(url)
        for attempt in range(3):
            if attempt:
                self._sleep(1.5 * attempt)
            try:
                response = self._client.get(url, params=params, headers=headers)
            except httpx.HTTPError as error:
                last_error = ProviderUnavailable(type(error).__name__)
                continue
            status = response.status_code
            if status == 200:
                try:
                    return response.json()
                except ValueError as error:
                    raise ProviderMalformed("response is not JSON") from error
            if status in (401, 403):
                raise ProviderAuthError(f"HTTP {status}")
            if status in (404, 410):
                raise ProviderNotFound(f"HTTP {status}")
            if status == 429:
                wait = response.headers.get("retry-after", "")
                if wait.isdigit() and int(wait) <= 10 and attempt < 2:
                    self._sleep(int(wait))
                    last_error = ProviderRateLimited("HTTP 429")
                    continue
                raise ProviderRateLimited("HTTP 429")
            if status >= 500:
                last_error = ProviderUnavailable(f"HTTP {status}")
                continue
            raise ProviderMalformed(f"HTTP {status}")
        raise last_error

    def close(self) -> None:
        self._client.close()


class JobProvider(ABC):
    key: str
    name: str
    # official = the employer publishes the board itself; aggregator = a third party republishes listings.
    kind: str = "official"
    attribution: str = ""
    docs_url: str = ""

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    @classmethod
    def configured(cls) -> bool:
        return True

    @abstractmethod
    def fetch(self, board: str, is_relevant: Callable[[str], bool]) -> FetchResult:
        """Read the board. Listings whose title is not relevant may be skipped before costly detail calls."""

    def is_open(self, board: str, external_id: str) -> bool | None:
        """Check one listing now. None means the provider cannot answer for a single listing."""
        return None


def parse_datetime(value: Any) -> datetime | None:
    """Accept ISO strings and epoch milliseconds. Unreadable dates become None rather than a guess."""
    if value in (None, ""):
        return None
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value / 1000, UTC)
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, OSError, OverflowError):
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def expect_list(payload: Any, *path: str) -> list[dict]:
    for part in path:
        payload = payload.get(part) if isinstance(payload, dict) else None
    if not isinstance(payload, list):
        raise ProviderMalformed(f"expected a list at {'.'.join(path) or 'the top level'}")
    return [item for item in payload if isinstance(item, dict)]


def safe_url(value: Any) -> str:
    """Only absolute http(s) links from a provider are ever stored or shown."""
    text = str(value or "").strip()
    parts = urlsplit(text)
    return text[:600] if parts.scheme in ("http", "https") and parts.netloc else ""
