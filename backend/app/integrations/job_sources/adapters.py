"""Adapters for employer job boards and public job feeds.

Each adapter only knows its provider's format. To add a source, write one class and register it in PROVIDERS.
"""

import re
from collections.abc import Callable
from urllib.parse import quote

from app.core.config import get_settings
from app.data.places import CURRENCY_BY_COUNTRY
from app.integrations.job_sources.base import (
    FetchResult,
    JobProvider,
    ProviderMalformed,
    ProviderNotConfigured,
    ProviderNotFound,
    RawJob,
    expect_list,
    parse_datetime,
    safe_url,
)
from app.modules.jobs.text import html_to_text, plain_to_text


def _arrangement(value: str | None, *texts: str) -> str:
    """Use the provider's own field first, then an explicit word in the title or location."""
    known = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite", "on-site": "onsite"}
    if value and value.lower() in known:
        return known[value.lower()]
    joined = " ".join(texts).lower()
    for word in ("hybrid", "remote"):
        if word in joined:
            return word
    return "unspecified"


class Greenhouse(JobProvider):
    key = "greenhouse"
    name = "Greenhouse"
    docs_url = "https://developers.greenhouse.io/job-board.html"
    base = "https://boards-api.greenhouse.io/v1/boards"

    def fetch(self, board: str, is_relevant: Callable[[str], bool]) -> FetchResult:
        items = expect_list(self.http.get_json(f"{self.base}/{quote(board)}/jobs", {"content": "true"}), "jobs")
        jobs = []
        for item in items:
            title = str(item.get("title") or "").strip()
            if not title or not is_relevant(title):
                continue
            location = str((item.get("location") or {}).get("name") or "")
            url = safe_url(item.get("absolute_url"))
            jobs.append(
                RawJob(
                    external_id=str(item["id"]),
                    title=title,
                    company_name=str(item.get("company_name") or ""),
                    description=html_to_text(str(item.get("content") or "")),
                    location_text=location,
                    arrangement=_arrangement(None, location, title),
                    source_url=url,
                    apply_url=url,
                    published_at=parse_datetime(item.get("first_published")),
                    deadline_at=parse_datetime(item.get("application_deadline")),
                )
            )
        return FetchResult(jobs, len(items), skipped=len(items) - len(jobs))

    def is_open(self, board: str, external_id: str) -> bool | None:
        try:
            self.http.get_json(f"{self.base}/{quote(board)}/jobs/{quote(external_id)}")
        except ProviderNotFound:
            return False
        return True


class Lever(JobProvider):
    key = "lever"
    name = "Lever"
    docs_url = "https://github.com/lever/postings-api"
    base = "https://api.lever.co/v0/postings"
    _periods = {"per-year-salary": "year", "per-month-salary": "month", "per-hour-wage": "hour"}

    def fetch(self, board: str, is_relevant: Callable[[str], bool]) -> FetchResult:
        items = expect_list(self.http.get_json(f"{self.base}/{quote(board)}", {"mode": "json"}))
        jobs = [self._job(i) for i in items if is_relevant(str(i.get("text") or ""))]
        return FetchResult(jobs, len(items), skipped=len(items) - len(jobs))

    def _job(self, item: dict) -> RawJob:
        categories = item.get("categories") or {}
        location = "; ".join(categories.get("allLocations") or [categories.get("location") or ""])
        sections = [plain_to_text(str(item.get("descriptionPlain") or ""))]
        for block in item.get("lists") or []:
            sections.append(f"## {str(block.get('text') or '').strip().rstrip(':')}")
            sections.append(html_to_text(str(block.get("content") or "")))
        sections.append(plain_to_text(str(item.get("additionalPlain") or "")))
        pay = item.get("salaryRange") or {}
        has_pay = bool(pay.get("min") and pay.get("max") and pay.get("currency"))
        return RawJob(
            external_id=str(item["id"]),
            title=str(item["text"]).strip(),
            description="\n".join(s for s in sections if s),
            location_text=location,
            country_hint=str(item.get("country") or ""),
            arrangement=_arrangement(item.get("workplaceType"), location),
            employment_type=str(categories.get("commitment") or ""),
            source_url=safe_url(item.get("hostedUrl")),
            apply_url=safe_url(item.get("applyUrl")) or safe_url(item.get("hostedUrl")),
            published_at=parse_datetime(item.get("createdAt")),
            salary_min=pay["min"] if has_pay else None,
            salary_max=pay["max"] if has_pay else None,
            salary_currency=pay["currency"] if has_pay else "",
            salary_period=self._periods.get(pay.get("interval", ""), "") if has_pay else "",
            salary_kind="stated" if has_pay else "",
        )

    def is_open(self, board: str, external_id: str) -> bool | None:
        try:
            self.http.get_json(f"{self.base}/{quote(board)}/{quote(external_id)}", {"mode": "json"})
        except ProviderNotFound:
            return False
        return True


class Ashby(JobProvider):
    key = "ashby"
    name = "Ashby"
    docs_url = "https://developers.ashbyhq.com/docs/public-job-posting-api"
    base = "https://api.ashbyhq.com/posting-api/job-board"
    _types = {"FullTime": "Full time", "PartTime": "Part time", "Intern": "Internship", "Contract": "Contract", "Temporary": "Temporary"}
    _periods = {"1 YEAR": "year", "1 MONTH": "month", "1 HOUR": "hour"}

    def fetch(self, board: str, is_relevant: Callable[[str], bool]) -> FetchResult:
        payload = self.http.get_json(f"{self.base}/{quote(board)}", {"includeCompensation": "true"})
        items = [i for i in expect_list(payload, "jobs") if i.get("isListed", True)]
        jobs = [self._job(i) for i in items if is_relevant(str(i.get("title") or ""))]
        return FetchResult(jobs, len(items), skipped=len(items) - len(jobs))

    def _job(self, item: dict) -> RawJob:
        address = (item.get("address") or {}).get("postalAddress") or {}
        places = [", ".join(p for p in (str(item.get("location") or ""), str(address.get("addressCountry") or "")) if p)]
        places += [str(s.get("location") or "") for s in item.get("secondaryLocations") or []]
        job = RawJob(
            external_id=str(item["id"]),
            title=str(item["title"]).strip(),
            description=html_to_text(str(item.get("descriptionHtml") or "")) or plain_to_text(str(item.get("descriptionPlain") or "")),
            location_text="; ".join(p for p in places if p),
            arrangement="remote" if item.get("isRemote") else _arrangement(item.get("workplaceType"), str(item.get("location") or "")),
            employment_type=self._types.get(str(item.get("employmentType")), str(item.get("employmentType") or "")),
            source_url=safe_url(item.get("jobUrl")),
            apply_url=safe_url(item.get("applyUrl")) or safe_url(item.get("jobUrl")),
            published_at=parse_datetime(item.get("publishedAt")),
        )
        for part in (item.get("compensation") or {}).get("summaryComponents") or []:
            if part.get("compensationType") == "Salary" and part.get("minValue") and part.get("currencyCode"):
                job.salary_min = part["minValue"]
                job.salary_max = part.get("maxValue") or part["minValue"]
                job.salary_currency = part["currencyCode"]
                job.salary_period = self._periods.get(str(part.get("interval")), "")
                job.salary_kind = "base"
                break
        return job


class SmartRecruiters(JobProvider):
    key = "smartrecruiters"
    name = "SmartRecruiters"
    docs_url = "https://developers.smartrecruiters.com/docs/posting-api"
    base = "https://api.smartrecruiters.com/v1/companies"
    max_pages = 10
    max_details = 60

    def fetch(self, board: str, is_relevant: Callable[[str], bool]) -> FetchResult:
        url = f"{self.base}/{quote(board)}/postings"
        items: list[dict] = []
        total = 0
        for page in range(self.max_pages):
            payload = self.http.get_json(url, {"limit": 100, "offset": page * 100})
            batch = expect_list(payload, "content")
            items += batch
            total = int(payload.get("totalFound") or len(items))
            if len(items) >= total or not batch:
                break
        relevant = [i for i in items if is_relevant(str(i.get("name") or ""))]
        jobs, notes = [], []
        for item in relevant[: self.max_details]:
            try:
                detail = self.http.get_json(f"{url}/{quote(str(item['id']))}")
            except ProviderNotFound:
                continue  # closed between the list call and the detail call
            jobs.append(self._job(item, detail))
        if len(relevant) > self.max_details:
            notes.append(f"Read {self.max_details} of {len(relevant)} relevant listings to stay within fair use.")
        complete = len(items) >= total and len(relevant) <= self.max_details
        return FetchResult(jobs, len(items), complete=complete, skipped=len(items) - len(relevant), notes=notes)

    def _job(self, item: dict, detail: dict) -> RawJob:
        sections = (detail.get("jobAd") or {}).get("sections") or {}
        parts = []
        for name in ("jobDescription", "qualifications", "additionalInformation"):
            block = sections.get(name) or {}
            if block.get("text"):
                parts += [f"## {block.get('title') or name}", html_to_text(str(block["text"]))]
        location = item.get("location") or {}
        arrangement = "remote" if location.get("remote") else "hybrid" if location.get("hybrid") else "unspecified"
        return RawJob(
            external_id=str(item["id"]),
            title=str(item["name"]).strip(),
            company_name=str((item.get("company") or {}).get("name") or ""),
            description="\n".join(parts),
            location_text=re.sub(r",\s*,", ",", str(location.get("fullLocation") or location.get("city") or "")),
            country_hint=str(location.get("country") or ""),
            arrangement=arrangement,
            employment_type=str((item.get("typeOfEmployment") or {}).get("label") or ""),
            source_url=safe_url(detail.get("postingUrl")),
            apply_url=safe_url(detail.get("applyUrl")) or safe_url(detail.get("postingUrl")),
            published_at=parse_datetime(item.get("releasedDate")),
        )

    def is_open(self, board: str, external_id: str) -> bool | None:
        try:
            detail = self.http.get_json(f"{self.base}/{quote(board)}/postings/{quote(external_id)}")
        except ProviderNotFound:
            return False
        return bool(detail.get("active", True))


class Remotive(JobProvider):
    """Remote jobs feed. Its terms ask for a visible credit, a link back, and no sign-up wall on listings."""

    key = "remotive"
    name = "Remotive"
    kind = "aggregator"
    attribution = "Listing provided by Remotive"
    docs_url = "https://remotive.com/remote-jobs/api"

    def fetch(self, board: str, is_relevant: Callable[[str], bool]) -> FetchResult:
        payload = self.http.get_json("https://remotive.com/api/remote-jobs", {"category": board})
        items = expect_list(payload, "jobs")
        jobs = [
            RawJob(
                external_id=str(i["id"]),
                title=str(i["title"]).strip(),
                company_name=str(i.get("company_name") or ""),
                description=html_to_text(str(i.get("description") or "")),
                location_text=str(i.get("candidate_required_location") or "").replace(",", ";"),
                arrangement="remote",
                employment_type=str(i.get("job_type") or "").replace("_", " ").capitalize(),
                source_url=safe_url(i.get("url")),
                apply_url=safe_url(i.get("url")),
                published_at=parse_datetime(i.get("publication_date")),
            )
            for i in items
            if is_relevant(str(i.get("title") or ""))
        ]
        return FetchResult(jobs, len(items), skipped=len(items) - len(jobs))


class Adzuna(JobProvider):
    """Licensed job search. Boards are written as "country:search words", for example "in:data scientist"."""

    key = "adzuna"
    name = "Adzuna"
    kind = "aggregator"
    attribution = "Jobs by Adzuna"
    docs_url = "https://developer.adzuna.com/docs/search"

    @classmethod
    def configured(cls) -> bool:
        settings = get_settings()
        return bool(settings.adzuna_app_id and settings.adzuna_app_key)

    def fetch(self, board: str, is_relevant: Callable[[str], bool]) -> FetchResult:
        if not self.configured():
            raise ProviderNotConfigured("ADZUNA_APP_ID and ADZUNA_APP_KEY are not set")
        country, _, words = board.partition(":")
        if not re.fullmatch(r"[a-z]{2}", country) or not words:
            raise ProviderMalformed('board must look like "in:software engineer"')
        settings = get_settings()
        params = {
            "app_id": settings.adzuna_app_id,
            "app_key": settings.adzuna_app_key,
            "results_per_page": 50,
            "what": words,
            "max_days_old": 30,
            "content-type": "application/json",
        }
        items = expect_list(self.http.get_json(f"https://api.adzuna.com/v1/api/jobs/{country}/search/1", params), "results")
        jobs = []
        for i in items:
            title = re.sub(r"<[^>]+>", "", str(i.get("title") or "")).strip()
            if not is_relevant(title):
                continue
            url = safe_url(i.get("redirect_url"))
            has_pay = bool(i.get("salary_min") and i.get("salary_max"))
            jobs.append(
                RawJob(
                    external_id=str(i["id"]),
                    title=title,
                    company_name=str((i.get("company") or {}).get("display_name") or ""),
                    description=html_to_text(str(i.get("description") or "")),
                    description_is_partial=True,
                    location_text=str((i.get("location") or {}).get("display_name") or ""),
                    country_hint=country,
                    employment_type=str(i.get("contract_time") or "").replace("_", " ").capitalize(),
                    source_url=url,
                    apply_url=url,
                    published_at=parse_datetime(i.get("created")),
                    salary_min=i["salary_min"] if has_pay else None,
                    salary_max=i["salary_max"] if has_pay else None,
                    salary_currency=CURRENCY_BY_COUNTRY.get(country.upper(), "") if has_pay else "",
                    salary_period="year" if has_pay else "",
                    salary_kind=("estimated" if str(i.get("salary_is_predicted")) == "1" else "stated") if has_pay else "",
                )
            )
        return FetchResult(jobs, len(items), complete=False, skipped=len(items) - len(jobs))


class Demo(JobProvider):
    """Invented listings for exploring the product offline. Always labelled as demonstration data."""

    key = "demo"
    name = "Demonstration data"
    kind = "demo"
    attribution = "Demonstration listing, not a real vacancy"

    @classmethod
    def configured(cls) -> bool:
        return get_settings().demo_data

    def fetch(self, board: str, is_relevant: Callable[[str], bool]) -> FetchResult:
        from app.data.demo import demo_jobs

        jobs = demo_jobs()
        return FetchResult(jobs, len(jobs))


PROVIDERS: dict[str, type[JobProvider]] = {
    p.key: p for p in (Greenhouse, Lever, Ashby, SmartRecruiters, Remotive, Adzuna, Demo)
}
