"""The two tools that write the nudge file."""

from __future__ import annotations

from pathlib import Path

from zrb_nudge import settings
from zrb_nudge.schedule import (
    DEFAULT_WITHIN,
    add_schedule,
    describe_schedules,
    load_document,
    make_free_id,
    make_schedule,
    remove_schedule,
    save_document,
)


def AddSchedule(
    at: str,
    message: str,
    id: str = "",
    repeat: str = "daily",
    within: int = DEFAULT_WITHIN,
) -> str:
    """Schedule a reminder: the situation to bring up, and when.

    The reminder starts a turn of its own at that time, so `message` describes the moment,
    not the words to say: the turn speaks in its own voice.

    Args:
      at: Time of day on the 24-hour clock, like "12:30".
      message: The situation, written the way you would want to be reminded of it, e.g.
        "It is lunchtime and the user is still working".
      id: A short name for RemoveSchedule and the file. Empty names it after the message's
        first words.
      repeat: `daily`, `weekdays` (Monday to Friday) or `once`. A `once` reminder removes
        itself after it is said, so use it for today's one thing.
      within: Minutes after `at` that the reminder is still worth saying, so a zrb started
        late still says it. Past that the moment is gone until the next day.
    """
    try:
        return _add_schedule(settings.FILE, id, at, message, within, repeat)
    except (OSError, ValueError) as error:
        return f"Not added: {error}"


def RemoveSchedule(id: str) -> str:
    """Remove a scheduled reminder. It stops at once; no restart is needed.

    When the user asked for it, say in your own words what you removed; when you are only
    tidying up, nothing needs saying.

    Args:
      id: The reminder's id, as AddSchedule or this tool's own reply named it.
    """
    try:
        return _remove_schedule(settings.FILE, id)
    except (OSError, ValueError) as error:
        return f"Not removed: {error}"


def _add_schedule(
    path: Path, schedule_id: str, at: str, message: str, within: int, repeat: str
) -> str:
    document = load_document(path)
    entry = make_schedule(
        schedule_id or make_free_id(document, message), at, message, within, repeat
    )
    document = add_schedule(document, entry)
    save_document(path, document)
    return f"Added {entry.id}.\n\n{describe_schedules(document)}"


def _remove_schedule(path: Path, schedule_id: str) -> str:
    document = load_document(path)
    document, removed = remove_schedule(document, str(schedule_id).strip())
    save_document(path, document)
    return (
        f"Removed {removed.id} ({removed.at}, {removed.repeat}).\n\n"
        f"{describe_schedules(document)}"
    )
