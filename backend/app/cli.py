"""Command line tools.

    python -m app.cli migrate              create or upgrade the database and load the catalogue
    python -m app.cli sync                 synchronise every due source now
    python -m app.cli make-admin EMAIL     give an existing account the admin role
    python -m app.cli reset-password EMAIL set a new random password for someone who lost theirs
    python -m app.cli check-links          check every learning resource and careers page
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor

import httpx
from alembic import command
from alembic.config import Config
from sqlalchemy import delete, select

from app.core.config import BACKEND_ROOT, get_settings
from app.core.security import hash_password, new_token
from app.db.base import utcnow
from app.db.models import AuthSession, Company, JobSyncRun, LearningResource, User
from app.db.session import SessionLocal
from app.seed import seed


def migrate() -> None:
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    command.upgrade(config, "head")
    with SessionLocal() as db:
        seed(db)


def sync() -> int:
    from app.worker import tick

    count = tick()
    with SessionLocal() as db:
        runs = db.scalars(select(JobSyncRun).order_by(JobSyncRun.id.desc()).limit(count)).all()
        for run in reversed(runs):
            print(f"{run.source.provider:16}{run.source.board:32}{run.status:11}fetched={run.fetched:<5}new={run.created:<5}duplicates={run.duplicates:<4}{run.error}")
        return 1 if runs and all(r.status == "failed" for r in runs) else 0


def make_admin(email: str) -> int:
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email.lower()))
        if user is None:
            print("No account uses that email. Sign up first.")
            return 1
        user.role = "admin"
        db.commit()
    print(f"{email} is now an administrator.")
    return 0


def reset_password(email: str) -> int:
    """There is no mail service, so whoever runs the site hands over a one-time password. Every session ends."""
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email.lower()))
        if user is None:
            print("No account uses that email.")
            return 1
        password = new_token()[:16]
        user.password_hash = hash_password(password)
        db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
        db.commit()
    print(f"New password for {email}: {password}\nSign in with it, then choose your own under Settings.")
    return 0


def _status(url: str) -> int:
    headers = {"User-Agent": get_settings().provider_user_agent, "Accept": "text/html,*/*"}
    try:
        with httpx.Client(timeout=20, follow_redirects=True, headers=headers) as client, client.stream("GET", url) as response:
            return response.status_code
    except httpx.HTTPError:
        return 0


def check_links() -> int:
    """Record the status of each resource. 401, 403 and 429 mean the site blocks automated checks, not that the page is gone."""
    with SessionLocal() as db:
        resources = db.scalars(select(LearningResource).where(LearningResource.active.is_(True))).all()
        companies = db.scalars(select(Company).where(Company.origin == "curated")).all()
        with ThreadPoolExecutor(8) as pool:
            statuses = list(pool.map(_status, [r.url for r in resources]))
            careers = list(pool.map(_status, [c.careers_url for c in companies]))
        broken = 0
        for row, status in zip(resources, statuses, strict=True):
            row.last_checked_at, row.last_check_status = utcnow(), status or 599
            if status in (0, 404, 410) or status >= 500:
                broken += 1
                row.active = status not in (404, 410)  # a removed page is hidden until an administrator shows it again
                print(f"BROKEN {status} {row.skill_key} {row.url}")
        for company, status in zip(companies, careers, strict=True):
            if 200 <= status < 400:
                company.verified_at = utcnow()
            elif status in (0, 404, 410) or status >= 500:
                broken += 1
                print(f"BROKEN {status} {company.slug} {company.careers_url}")
        db.commit()
    ok = sum(200 <= s < 400 for s in statuses)
    print(f"resources: {ok} of {len(statuses)} answered; careers pages: {sum(200 <= s < 400 for s in careers)} of {len(careers)} answered; {broken} need attention")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate")
    commands.add_parser("sync")
    commands.add_parser("check-links")
    commands.add_parser("make-admin").add_argument("email")
    commands.add_parser("reset-password").add_argument("email")
    args = parser.parse_args()
    if args.command == "migrate":
        migrate()
        return 0
    if args.command == "sync":
        return sync()
    if args.command == "check-links":
        return check_links()
    if args.command == "reset-password":
        return reset_password(args.email)
    return make_admin(args.email)


if __name__ == "__main__":
    sys.exit(main())
