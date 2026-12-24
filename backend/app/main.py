import logging
import re
import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError, OperationalError

from app.core.clock import set_zone
from app.core.config import get_settings
from app.core.logging import configure_logging, request_id
from app.db.base import new_id, utcnow
from app.db.models import ErrorRecord, JobSource, SystemState
from app.db.session import SessionLocal
from app.integrations.job_sources.adapters import PROVIDERS

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("careerforge")
API = "/api/v1"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    stop = threading.Event()
    thread = None
    if settings.worker_in_api and settings.environment != "test":
        from app.worker import run

        thread = threading.Thread(target=run, args=(stop,), name="worker", daemon=True)
        thread.start()
    yield
    stop.set()
    if thread:
        thread.join(timeout=5)


app = FastAPI(
    title="CareerForge API",
    version="1.0.0",
    description="Job discovery, explainable matching, learning plans and interview practice.",
    lifespan=lifespan,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None,
    openapi_url=None if settings.is_production else "/openapi.json",
)

from app.api.routes import (  # noqa: E402
    admin,
    auth,
    catalog,
    companies,
    interviews,
    jobs,
    learning,
    profile,
    progress,
    tracking,
)

for module in (auth, catalog, profile, jobs, companies, tracking, learning, interviews, progress, admin):
    app.include_router(module.router, prefix=API)


@app.middleware("http")
async def guard(request: Request, call_next):
    """Request id, cross-site protection for changes, and safe response headers."""
    given = request.headers.get("x-request-id", "")
    rid = given if re.fullmatch(r"[A-Za-z0-9-]{8,32}", given) else new_id()
    request_id.set(rid)
    set_zone(request.headers.get("x-timezone"))
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        # Browsers always send Origin with cross-site changes. Tools without cookies are unaffected.
        if origin and origin.rstrip("/") not in settings.origins:
            return JSONResponse({"detail": "This request came from an unexpected site."}, 403)
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"] = "DENY"
    if request.url.path.startswith(API):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(RequestValidationError)
async def invalid_input(_: Request, error: RequestValidationError) -> JSONResponse:
    """One readable message plus field details. The submitted values are not repeated."""
    fields = [{"field": ".".join(str(p) for p in e["loc"] if p not in ("body", "query", "path")), "message": e["msg"].removeprefix("Value error, ")} for e in error.errors()]
    return JSONResponse({"detail": fields[0]["message"] if fields else "Please check your input.", "fields": fields}, 422)


@app.exception_handler(IntegrityError)
async def already_there(_: Request, __: IntegrityError) -> JSONResponse:
    """Two identical requests at the same moment, such as a double click. The first one has been saved."""
    return JSONResponse({"detail": "This was already saved."}, 409)


@app.exception_handler(DataError)
async def cannot_be_stored(_: Request, __: DataError) -> JSONResponse:
    """PostgreSQL refuses some values that Python accepts, such as text with a NUL character."""
    return JSONResponse({"detail": "Something you entered contains characters or numbers that cannot be saved. Please remove them and try again."}, 422)


@app.exception_handler(OperationalError)
async def database_down(request: Request, error: OperationalError) -> JSONResponse:
    logger.error("database error", extra={"path": request.url.path, "kind": type(error.orig).__name__})
    return JSONResponse({"detail": "The database is not available right now. Please try again shortly."}, 503)


@app.exception_handler(Exception)
async def unexpected(request: Request, error: Exception) -> JSONResponse:
    route = request.scope.get("route")
    location = f"{request.method} {getattr(route, 'path', request.url.path)}"
    logger.error("unhandled error", exc_info=error, extra={"location": location})
    try:
        with SessionLocal() as db:
            # The message can contain personal data, so only its type and origin are kept.
            frame = error.__traceback__
            while frame and frame.tb_next:
                frame = frame.tb_next
            where = f"{frame.tb_frame.f_code.co_name} line {frame.tb_lineno}" if frame else "unknown"
            db.add(ErrorRecord(request_id=request_id.get(), location=location[:200], kind=type(error).__name__[:80], detail=where))
            db.commit()
    except Exception:
        logger.exception("could not record error")
    return JSONResponse({"detail": "Something went wrong on our side. It has been recorded.", "request_id": request_id.get()}, 500)


@app.get("/health", tags=["health"])
def health() -> dict:
    """The process is running."""
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"])
def ready() -> JSONResponse:
    """The database answers and the worker has been seen recently."""
    try:
        with SessionLocal() as db:
            db.execute(text("select 1"))
            worker = db.get(SystemState, "worker_heartbeat")
            age = (utcnow() - worker.updated_at).total_seconds() if worker else None
            failing = sum(1 for s in db.query(JobSource).filter(JobSource.enabled.is_(True)) if s.consecutive_failures and PROVIDERS[s.provider].configured())
    except Exception as error:
        raise HTTPException(503, "database unavailable") from error
    return JSONResponse({"status": "ok", "database": "ok", "worker": "ok" if age is not None and age < 900 else "not seen recently", "failing_sources": failing})
