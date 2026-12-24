"""The person's own calendar day. Servers usually run on UTC, where an Indian morning is still yesterday."""

from contextvars import ContextVar
from datetime import UTC, date, datetime, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_zone: ContextVar[tzinfo] = ContextVar("zone", default=UTC)


def set_zone(name: str | None) -> None:
    """Use a zone name such as Asia/Kolkata. Unknown names fall back to UTC."""
    try:
        _zone.set(ZoneInfo(name) if name and len(name) < 60 else UTC)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        _zone.set(UTC)


def today() -> date:
    return datetime.now(_zone.get()).date()


def local_day(moment: datetime) -> date:
    return moment.astimezone(_zone.get()).date()
