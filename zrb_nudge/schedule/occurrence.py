"""Which scheduled moment holds now, and whether it has been said."""

from __future__ import annotations

import datetime

from zrb_nudge.schedule.model import Document, Schedule


def find_moment(entry: Schedule, now: datetime.datetime) -> datetime.datetime | None:
    """The scheduled moment whose window holds `now`.

    It is today's moment, or yesterday's when the window runs past midnight.
    """
    for day in (now.date(), now.date() - datetime.timedelta(days=1)):
        if not entry.is_scheduled_on(day):
            continue
        start = _get_moment_start(day, entry.minutes_into_day)
        if start <= now < start + datetime.timedelta(minutes=entry.within):
            return start
    return None


def find_pending_schedule(
    document: Document, now: datetime.datetime
) -> tuple[Schedule, datetime.datetime] | None:
    """The earliest moment that is due and unsaid, with what to say for it."""
    due = _collect_due_moments(document, now)
    if not due:
        return None
    start, _, entry = min(due, key=lambda item: (item[0], item[1]))
    return entry, start


def mark_said(
    document: Document, entry: Schedule, start: datetime.datetime
) -> Document:
    """A moment used: written down, and a one-off schedule dropped, since it is spent.

    The ledger keeps only what is still scheduled, so an entry deleted from the file
    by hand leaves nothing behind on the next write.
    """
    is_once = entry.repeat == "once"
    remaining = [
        other
        for other in document.schedules
        if not (is_once and other.id == entry.id)
    ]
    kept = {other.id for other in remaining}
    said = {name: used for name, used in document.said.items() if name in kept}
    if not is_once:
        said[entry.id] = start.isoformat(timespec="minutes")
    return Document(remaining, said)


def _collect_due_moments(
    document: Document, now: datetime.datetime
) -> list[tuple[datetime.datetime, int, Schedule]]:
    due = []
    for order, entry in enumerate(document.schedules):
        start = find_moment(entry, now)
        if start is None or _is_said(document, entry, start):
            continue
        due.append((start, order, entry))
    return due


def _is_said(document: Document, entry: Schedule, start: datetime.datetime) -> bool:
    """Whether this exact moment has already been used.

    A ledger nobody can read silences nothing: the day is said again rather than lost.
    """
    last = document.said.get(entry.id)
    if not last:
        return False
    try:
        return datetime.datetime.fromisoformat(last) >= start
    except ValueError:
        return False


def _get_moment_start(day: datetime.date, minutes: int) -> datetime.datetime:
    return datetime.datetime.combine(day, datetime.time()) + datetime.timedelta(
        minutes=minutes
    )
