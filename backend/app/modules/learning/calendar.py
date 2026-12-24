"""The study plan as a calendar file (RFC 5545) that phones and calendar programs can import."""

from collections.abc import Iterable
from datetime import datetime, time, timedelta

from app.db.models import PlannerTask

_STARTS = {"morning": time(8), "afternoon": time(14), "evening": time(18, 30), "night": time(21)}


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line: str) -> str:
    """Lines may hold 75 bytes; longer ones continue on the next line after a space."""
    parts, current = [], ""
    for char in line:
        if len((current + char).encode()) > (75 if not parts else 74):
            parts.append(current)
            current = ""
        current += char
    return "\r\n ".join([*parts, current])


def study_calendar(tasks: Iterable[PlannerTask], preferred_time: str, stamp: datetime) -> str:
    """Sessions of a day follow each other from the preferred time. Times have no zone, so they stay the same on the clock."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CareerForge//Study plan//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Study plan"]
    free_from: dict = {}
    for task in tasks:
        start = free_from.get(task.day) or datetime.combine(task.day, _STARTS.get(preferred_time, _STARTS["evening"]))
        end = start + timedelta(minutes=task.minutes)
        free_from[task.day] = end
        lines += [
            "BEGIN:VEVENT", f"UID:{task.id}@careerforge", f"DTSTAMP:{stamp:%Y%m%dT%H%M%SZ}", f"DTSTART:{start:%Y%m%dT%H%M%S}", f"DTEND:{end:%Y%m%dT%H%M%S}",
            f"SUMMARY:{_escape(task.title)}", "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-PT10M", f"DESCRIPTION:{_escape(task.title)}", "END:VALARM", "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(map(_fold, lines)) + "\r\n"
