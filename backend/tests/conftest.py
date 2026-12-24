import json
import os
import tempfile
from pathlib import Path

# Settings are read at import time, so the environment is prepared before the application loads.
_DIR = Path(tempfile.mkdtemp(prefix="careerforge-tests-"))
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_DIR / 'test.db'}")
os.environ.update(ENVIRONMENT="test", STORAGE_DIR=str(_DIR / "storage"), WORKER_IN_API="false", LOG_LEVEL="INFO", PROVIDER_REPLAY_URL="", LLM_BASE_URL="", LLM_MODEL="")

import httpx  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.api.deps import SESSION_COOKIE  # noqa: E402
from app.cli import migrate  # noqa: E402
from app.core.security import limiter  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.integrations.job_sources.base import HttpClient  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures" / "providers"


@pytest.fixture(scope="session", autouse=True)
def schema():
    """Build the schema through the real migration, not through the models."""
    Base.metadata.drop_all(engine)
    with engine.begin() as connection:
        connection.exec_driver_sql("DROP TABLE IF EXISTS alembic_version")
    migrate()


@pytest.fixture(autouse=True)
def clean(schema):
    yield
    limiter.reset()
    with engine.begin() as connection:
        if connection.dialect.name == "postgresql":
            names = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
            connection.exec_driver_sql(f"TRUNCATE {names} RESTART IDENTITY CASCADE")
        else:
            connection.exec_driver_sql("PRAGMA defer_foreign_keys=ON")
            for table in reversed(Base.metadata.sorted_tables):
                connection.execute(table.delete())
    with SessionLocal() as session:
        seed(session)


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


class FakeProviders:
    """Answers provider requests from fixture files. Tests can override a response or make a host fail."""

    def __init__(self):
        self.overrides: dict[str, httpx.Response | Exception | dict | list] = {}
        self.calls: list[str] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        name = (request.url.host + request.url.path).strip("/").replace("/", "__")
        self.calls.append(name)
        for key, value in self.overrides.items():
            if name.startswith(key):
                if isinstance(value, Exception):
                    raise value
                return value if isinstance(value, httpx.Response) else httpx.Response(200, json=value)
        path = FIXTURES / f"{name}.json"
        return httpx.Response(200, json=json.loads(path.read_text())) if path.exists() else httpx.Response(404, json={"error": "not found"})

    def client(self) -> HttpClient:
        return HttpClient(transport=httpx.MockTransport(self.handler), sleep=lambda _: None)


@pytest.fixture
def providers():
    return FakeProviders()


@pytest.fixture
def synced(db, providers):
    """A database with every fixture source synchronised."""
    from sqlalchemy import select

    from app.db.models import JobSource
    from app.modules.jobs.ingest import sync_source

    names = ("razorpaysoftwareprivatelimited", "meesho", "sarvam", "Freshworks", "software-dev")
    for source in db.scalars(select(JobSource).where(JobSource.board.in_(names)).order_by(JobSource.id)).all():
        run = sync_source(db, source, providers.client())
        assert run.status == "succeeded", run.error
    return db


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def sign_up(client: TestClient, email="asha@example.com", name="Asha Rao") -> TestClient:
    response = client.post("/api/v1/auth/signup", json={"name": name, "email": email, "password": "violet-harbor-42"})
    assert response.status_code == 201, response.text
    assert SESSION_COOKIE in client.cookies
    return client


def quick_start(client: TestClient, role="backend", experience="1-2", skills=(("python", 2), ("sql", 2), ("rest-api", 2), ("git", 2)), country="IN"):
    response = client.post(
        "/api/v1/profile/quick-start",
        json={"role": role, "experience": experience, "skills": [{"skill": k, "level": v} for k, v in skills], "country": country},
    )
    assert response.status_code == 204, response.text


@pytest.fixture
def member(client):
    sign_up(client)
    quick_start(client)
    return client


@pytest.fixture
def other():
    """A second person with their own session."""
    with TestClient(app, raise_server_exceptions=False) as second:
        sign_up(second, "ben@example.com", "Ben")
        quick_start(second, role="frontend", skills=(("react", 2), ("javascript", 2)))
        yield second
