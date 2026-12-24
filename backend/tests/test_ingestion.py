import json
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.db.base import utcnow
from app.db.models import Company, JobListing, JobSource, JobSyncRun
from app.integrations.job_sources.adapters import PROVIDERS, Adzuna, Ashby, Greenhouse, Lever, SmartRecruiters
from app.integrations.job_sources.base import (
    ProviderAuthError,
    ProviderMalformed,
    ProviderNotFound,
    ProviderRateLimited,
    ProviderUnavailable,
    RawJob,
    safe_url,
)
from app.modules.jobs.ingest import claim_source, due_sources, freshness, sync_source, verify_listing
from tests.conftest import FIXTURES

RAZORPAY = "razorpaysoftwareprivatelimited"
GH_JOBS = f"boards-api.greenhouse.io__v1__boards__{RAZORPAY}__jobs"


def source(db, board=RAZORPAY) -> JobSource:
    return db.scalar(select(JobSource).where(JobSource.board == board))


def open_jobs(db):
    return db.scalars(select(JobListing).where(JobListing.expired_at.is_(None), JobListing.duplicate_of_id.is_(None))).all()


def test_greenhouse_listing_is_normalised(db, providers):
    run = sync_source(db, source(db), providers.client())
    assert (run.fetched, run.created, run.out_of_scope, run.duplicates) == (5, 4, 1, 1)
    job = db.scalar(select(JobListing).where(JobListing.external_id == "1001"))
    assert job.company.slug == "razorpay" and job.role_key == "backend"
    assert (job.min_years, job.max_years) == (1, 2)
    assert job.source_url == f"https://job-boards.greenhouse.io/{RAZORPAY}/jobs/1001"
    assert {(p.country, p.city) for p in job.places} == {("IN", "Bengaluru")}
    assert {r.skill_key for r in job.requirements if r.kind == "required"} >= {"sql", "rest-api", "git", "testing"}
    assert "<" not in job.description
    senior = db.scalar(select(JobListing).where(JobListing.external_id == "1002"))
    assert (senior.salary_min, senior.salary_currency, senior.salary_period) == (180000, "USD", "year") and senior.sponsorship == "not_offered"


def test_all_providers_produce_traceable_listings(synced):
    jobs = open_jobs(synced)
    assert {PROVIDERS[j.source.provider].name for j in jobs} == {"Greenhouse", "Lever", "Ashby", "SmartRecruiters", "Remotive"}
    for job in jobs:
        assert job.source_url.startswith("https://") and job.verified_at and job.retrieved_at
    lever = next(j for j in jobs if j.source.provider == "lever")
    assert lever.arrangement == "hybrid" and lever.salary_max == 4_000_000 and lever.salary_currency == "INR"
    assert len({p.city for p in lever.places}) == 2
    assert not any(j.title == "Hidden Engineer" for j in jobs)


def test_second_sync_changes_nothing(db, providers):
    sync_source(db, source(db), providers.client())
    run = sync_source(db, source(db), providers.client())
    assert (run.created, run.updated, run.unchanged, run.expired) == (0, 0, 4, 0)


def test_changed_listing_is_updated_in_place(db, providers):
    sync_source(db, source(db), providers.client())
    payload = json.loads((FIXTURES / f"{GH_JOBS}.json").read_text())
    payload["jobs"][0]["content"] = "<h3>Requirements</h3><ul><li>SQL and Python</li></ul>"
    providers.overrides[GH_JOBS] = payload
    run = sync_source(db, source(db), providers.client())
    assert run.updated == 1 and run.created == 0
    job = db.scalar(select(JobListing).where(JobListing.external_id == "1001"))
    assert {r.skill_key for r in job.requirements} == {"sql", "python"}


def _changed(field, value):
    payload = json.loads((FIXTURES / f"{GH_JOBS}.json").read_text())
    payload["jobs"][0][field] = value
    return payload


def test_new_closing_date_is_noticed(db, providers):
    sync_source(db, source(db), providers.client())
    providers.overrides[GH_JOBS] = _changed("application_deadline", "2027-03-01T00:00:00Z")
    assert sync_source(db, source(db), providers.client()).updated == 1
    assert db.scalar(select(JobListing).where(JobListing.external_id == "1001")).deadline_at.year == 2027


def test_better_reading_rules_reach_stored_listings(db, providers, monkeypatch):
    sync_source(db, source(db), providers.client())
    monkeypatch.setattr("app.modules.jobs.ingest.READER_VERSION", "next")
    assert sync_source(db, source(db), providers.client()).updated == 4


def test_a_large_board_that_is_suddenly_empty_is_not_believed_at_once(db, providers):
    payload = json.loads((FIXTURES / f"{GH_JOBS}.json").read_text())
    first = payload["jobs"][0]
    payload["jobs"] = [first | {"id": 5000 + i, "title": f"Backend Engineer {i}"} for i in range(12)]
    providers.overrides[GH_JOBS] = payload
    sync_source(db, source(db), providers.client())
    providers.overrides[GH_JOBS] = {"jobs": []}
    for _ in range(3):
        assert sync_source(db, source(db), providers.client()).status == "failed"
        assert len(open_jobs(db)) == 12
    assert sync_source(db, source(db), providers.client()).expired == 12  # the board is really empty


def test_missing_listing_expires_and_can_return(db, providers):
    sync_source(db, source(db), providers.client())
    original = dict(providers.overrides)
    providers.overrides[GH_JOBS] = {"jobs": []}
    assert sync_source(db, source(db), providers.client()).expired == 4
    assert open_jobs(db) == []
    job = db.scalar(select(JobListing))
    assert freshness(job) == "expired"
    providers.overrides = original
    sync_source(db, source(db), providers.client())
    assert len(open_jobs(db)) == 3


def test_same_job_from_two_providers_shows_once_from_the_employer(synced):
    rows = synced.scalars(select(JobListing).where(JobListing.title == "Backend Engineer")).all()
    shown = [j for j in rows if j.duplicate_of_id is None]
    assert len(rows) == 3 and len(shown) == 1 and shown[0].source.provider == "greenhouse"


def test_duplicate_is_promoted_when_the_original_closes(synced, providers):
    providers.overrides[GH_JOBS] = {"jobs": []}
    sync_source(synced, source(synced), providers.client())
    shown = [j for j in open_jobs(synced) if j.title == "Backend Engineer"]
    assert [j.source.provider for j in shown] == ["remotive"]


def test_aggregator_employer_joins_the_existing_company(synced):
    assert synced.scalar(select(func.count()).select_from(Company).where(Company.name.ilike("%razorpay%"))) == 1


@pytest.mark.parametrize(
    "response,error",
    [
        (httpx.Response(401), ProviderAuthError), (httpx.Response(403), ProviderAuthError), (httpx.Response(404), ProviderNotFound),
        (httpx.Response(429, headers={"retry-after": "900"}), ProviderRateLimited), (httpx.Response(503), ProviderUnavailable),
        (httpx.Response(200, text="<html>"), ProviderMalformed), (httpx.Response(200, json={"unexpected": 1}), ProviderMalformed),
        (httpx.ConnectTimeout("slow"), ProviderUnavailable), (httpx.Response(302, headers={"location": "http://169.254.169.254/"}), ProviderMalformed),
    ],
)
def test_provider_failures_are_typed(providers, response, error):
    providers.overrides["boards-api"] = response
    with pytest.raises(error):
        Greenhouse(providers.client()).fetch("any", lambda _: True)


def test_temporary_failure_is_retried_three_times(providers):
    providers.overrides["boards-api"] = httpx.Response(500)
    with pytest.raises(ProviderUnavailable):
        Greenhouse(providers.client()).fetch("any", lambda _: True)
    assert len(providers.calls) == 3


def test_failed_sync_keeps_earlier_jobs_and_backs_off(db, providers):
    sync_source(db, source(db), providers.client())
    providers.overrides["boards-api"] = httpx.Response(503)
    run = sync_source(db, source(db), providers.client())
    row = source(db)
    assert run.status == "failed" and row.consecutive_failures == 1 and row.locked_until is None
    assert len(open_jobs(db)) == 3
    assert row.id not in [s.id for s in due_sources(db)]
    row.last_attempt_at = utcnow() - timedelta(minutes=20)
    db.commit()
    assert row.id in [s.id for s in due_sources(db)]


def test_unexpected_error_does_not_escape(db, providers):
    providers.overrides[GH_JOBS] = {"jobs": [{"title": "Backend Engineer"}]}  # no id
    run = sync_source(db, source(db), providers.client())
    assert run.status == "failed" and run.error == "Unexpected KeyError"


def test_only_one_worker_can_claim_a_source(db):
    row = source(db)
    assert claim_source(db, row.id) is True
    assert claim_source(db, row.id) is False
    assert sync_source(db, row) is None


def test_freshness_states(db, providers):
    sync_source(db, source(db), providers.client())
    job = open_jobs(db)[0]
    assert freshness(job) == "live"
    job.verified_at = utcnow() - timedelta(hours=get_settings().live_window_hours + 1)
    assert freshness(job) == "cached"
    job.deadline_at = utcnow() - timedelta(days=1)
    assert freshness(job) == "expired"
    job.is_demo = True
    assert freshness(job) == "demo"


def test_single_listing_check(db, providers):
    sync_source(db, source(db), providers.client())
    job = db.scalar(select(JobListing).where(JobListing.external_id == "1001"))
    before = job.verified_at
    assert verify_listing(db, job, providers.client()) is True and job.verified_at > before
    providers.overrides[f"{GH_JOBS}__1001"] = httpx.Response(404)
    assert verify_listing(db, job, providers.client()) is False and job.expired_at is not None


def test_adzuna_needs_keys_and_marks_partial_text(monkeypatch, providers):
    assert Adzuna.configured() is False
    monkeypatch.setattr(get_settings(), "adzuna_app_id", "id")
    monkeypatch.setattr(get_settings(), "adzuna_app_key", "key")
    job = Adzuna(providers.client()).fetch("in:software engineer", lambda _: True).jobs[0]
    assert job.title == "Software Engineer" and job.description_is_partial and job.salary_kind == "estimated" and job.salary_currency == "INR"


def test_unconfigured_sources_are_never_due(db):
    assert "adzuna" not in {s.provider for s in due_sources(db)}


def test_smartrecruiters_skips_details_of_irrelevant_jobs(providers):
    result = SmartRecruiters(providers.client()).fetch("Freshworks", lambda t: "QA" in t)
    assert len(result.jobs) == 1 and result.skipped == 1
    assert not any("7002" in c for c in providers.calls)


@pytest.mark.parametrize("value", ["javascript:alert(1)", "data:text/html,x", "//evil.example", "", None, "ftp://x/y"])
def test_unsafe_links_are_dropped(value):
    assert safe_url(value) == ""


def test_run_history_is_recorded(synced):
    assert synced.scalar(select(func.count()).select_from(JobSyncRun).where(JobSyncRun.status == "succeeded")) == 5


@pytest.mark.live
@pytest.mark.parametrize("adapter,board", [(Greenhouse, "stripe"), (Lever, "meesho"), (Ashby, "sarvam"), (SmartRecruiters, "Freshworks"), (PROVIDERS["remotive"], "software-dev")])
def test_live_provider(adapter, board):
    """Real network call. Run with: pytest -m live"""
    from app.data.roles import classify_role
    from app.integrations.job_sources.base import HttpClient

    result = adapter(HttpClient()).fetch(board, lambda title: classify_role(title) is not None)
    assert result.fetched > 0
    for job in result.jobs[:20]:
        assert job.external_id and job.title and job.source_url.startswith("https://")


def test_a_broken_character_in_one_listing_is_dropped():
    job = RawJob(external_id="1", title="Back\x00end \ud83dEngineer", description="Python\x00", source_url="https://a.example", apply_url="https://a.example")
    assert (job.title, job.description) == ("Backend Engineer", "Python")
