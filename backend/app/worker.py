"""Background worker: scheduled synchronisation, alerts and clean-up.

Runs inside the API process by default. For production, set WORKER_IN_API=false and run `python -m app.worker`.
"""

import logging
import signal
import threading

from sqlalchemy import delete

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.base import utcnow
from app.db.models import AuthSession, JobSource, SystemState
from app.db.session import SessionLocal
from app.modules.jobs.alerts import run_alerts
from app.modules.jobs.ingest import due_sources, sync_source

logger = logging.getLogger(__name__)
TICK_SECONDS = 60


def heartbeat() -> None:
    with SessionLocal() as db:
        state = db.get(SystemState, "worker_heartbeat") or SystemState(key="worker_heartbeat", value=0)
        state.value += 1
        state.updated_at = utcnow()
        db.add(state)
        db.commit()


def tick(stop: threading.Event | None = None) -> int:
    """Do everything that is due once. Returns the number of sources synchronised."""
    heartbeat()
    with SessionLocal() as db:
        ids = [s.id for s in due_sources(db)]
    done = 0
    for source_id in ids:
        if stop and stop.is_set():
            break
        with SessionLocal() as db:
            source = db.get(JobSource, source_id)
            if source and sync_source(db, source):
                done += 1
        heartbeat()
    with SessionLocal() as db:
        if done:
            run_alerts(db)
        db.execute(delete(AuthSession).where(AuthSession.expires_at < utcnow()))
        db.commit()
    return done


def run(stop: threading.Event) -> None:
    logger.info("worker started")
    while not stop.is_set():
        try:
            tick(stop)
        except Exception:  # keep the schedule alive; the error is logged with its traceback
            logger.exception("worker tick failed")
        stop.wait(TICK_SECONDS)
    logger.info("worker stopped")


def main() -> None:
    configure_logging(get_settings().log_level)
    stop = threading.Event()
    for name in (signal.SIGINT, signal.SIGTERM):
        signal.signal(name, lambda *_: stop.set())
    run(stop)


if __name__ == "__main__":
    main()
