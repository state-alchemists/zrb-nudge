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
    """Schedule a reminder: what to say, and when.

    `at` is a time of day on the 24-hour clock, like "12:30". `message` is the situation
    itself, written the way you would want to be reminded of it ("It is lunchtime and the
    user is still working"), not the words to say: the turn says it in its own voice.

    `within` is how many minutes after `at` the reminder is still worth saying, so a zrb
    started late still says it; past that, the moment is gone and the next one is
    tomorrow. `repeat` is `daily`, `weekdays` (Monday to Friday) or `once`; a `once`
    reminder removes itself after it has been said, so use it for today's one thing.
    Leave `id` empty to name it after its first words; a name makes RemoveSchedule and
    the file readable.
    """
    try:
        return _add_schedule(settings.FILE, id, at, message, within, repeat)
    except (OSError, ValueError) as error:
        return f"Not added: {error}"


def RemoveSchedule(id: str) -> str:
    """Remove a scheduled reminder by its id, as AddSchedule or this tool's own answer
    named it. The reminder stops at once: the trigger reads the file, so nothing waits
    for a restart. Say what you removed in your own words when the user asked for it;
    when you are only tidying up, nothing needs saying."""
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
