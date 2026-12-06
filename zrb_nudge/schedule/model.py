"""The shapes the nudge file holds."""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field

from zrb_nudge.schedule.time_of_day import parse_time_of_day

REPEATS = ("daily", "weekdays", "once")
DEFAULT_WITHIN = 120
# Saturday: `date.weekday()` counts from Monday, so this is where a weekend starts.
WEEKEND_START = 5


@dataclass(frozen=True)
class Schedule:
    """One when-and-what: a time of day, how long its moment lasts, and what to say."""

    id: str
    at: str
    message: str
    within: int = DEFAULT_WITHIN
    repeat: str = "daily"

    @property
    def minutes_into_day(self) -> int:
        """The time of day as minutes from midnight."""
        return parse_time_of_day(self.at)

    minutes = minutes_into_day

    def is_scheduled_on(self, day: datetime.date) -> bool:
        """Whether a window opens on `day`."""
        return self.repeat != "weekdays" or day.weekday() < WEEKEND_START

    starts_on = is_scheduled_on


@dataclass
class Document:
    """The file: the schedules, and the moment each one last used."""

    schedules: list[Schedule] = field(default_factory=list)
    said: dict[str, str] = field(default_factory=dict)
