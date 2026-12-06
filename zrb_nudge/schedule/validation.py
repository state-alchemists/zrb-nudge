"""Turning what a tool or the file says into a Schedule."""

from __future__ import annotations

from zrb_nudge.schedule.model import DEFAULT_WITHIN, REPEATS, Schedule
from zrb_nudge.schedule.time_of_day import format_time_of_day, parse_time_of_day


def make_schedule(
    schedule_id: str,
    at: str,
    message: str,
    within: int = DEFAULT_WITHIN,
    repeat: str = "daily",
) -> Schedule:
    """One schedule, normalized, or a ValueError saying what is wrong with it."""
    name = _required_text(schedule_id, "id must be a name for the schedule")
    said = _required_text(message, "message must be what to tell the user")
    minutes = parse_time_of_day(at)
    return Schedule(
        id=name,
        at=format_time_of_day(minutes),
        message=said,
        within=_parse_within(within, at),
        repeat=_parse_repeat(repeat),
    )


def _required_text(value: object, error: str) -> str:
    text = str(value).strip()
    if not text:
        raise ValueError(error)
    return text


def _parse_within(value: object, at: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(
            f"within is how many minutes after {at} the moment is still true: "
            f"a whole number above zero; got {value!r}"
        )
    return value


def _parse_repeat(value: object) -> str:
    kind = str(value).strip().lower()
    if kind not in REPEATS:
        raise ValueError(f"repeat must be one of {', '.join(REPEATS)}; got {value!r}")
    return kind
