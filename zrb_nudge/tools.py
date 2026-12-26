"""The two tools that write the nudge file."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from pydantic import Field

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
    at: Annotated[
        str,
        Field(description='Time of day on the 24-hour clock, e.g. "12:30".'),
    ],
    message: Annotated[
        str,
        Field(
            description=(
                "The situation, written the way you would want to be reminded of it, "
                'e.g. "It is lunchtime and the user is still working".'
            )
        ),
    ],
    id: Annotated[
        str,
        Field(
            description=(
                "Short name for RemoveSchedule and the file; empty names it after the "
                "message's first words."
            )
        ),
    ] = "",
    repeat: Annotated[
        str,
        Field(
            description=(
                "`daily`, `weekdays` (Monday to Friday) or `once`, which removes itself "
                "after it is said; use `once` for today's one thing."
            )
        ),
    ] = "daily",
    within: Annotated[
        int,
        Field(
            description=(
                "Minutes after `at` the moment is still open, e.g. 90."
            )
        ),
    ] = DEFAULT_WITHIN,
) -> str:
    """Schedule a reminder: the situation to bring up, and when.

    A zrb that starts late still says it, as long as it starts inside the window
    `within` sets; past that the moment is gone until the next day.

    The reminder starts a turn of its own, so the message describes the moment,
    not the words to say: the turn speaks in its own voice.
    """
    try:
        return _add_schedule(settings.FILE, id, at, message, within, repeat)
    except (OSError, ValueError) as error:
        return f"Not added: {error}"


def RemoveSchedule(
    id: Annotated[
        str,
        Field(
            description=(
                "The reminder's id, as AddSchedule or this tool's own reply named it, "
                'e.g. "lunch".'
            )
        ),
    ],
) -> str:
    """Remove a scheduled reminder. It stops at once; no restart is needed.

    When the user asked for it, say in your own words what you removed; when you are only
    tidying up, nothing needs saying.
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
