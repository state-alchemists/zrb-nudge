"""The nudge file: schedules, windows, the ledger, and which moment is due.

One JSON object holds both `schedules` and `said`:

    {
      "schedules": [
        {"id": "lunch", "at": "12:00", "within": 120,
         "repeat": "daily", "message": "It is lunchtime and the user is working."}
      ],
      "said": {"lunch": "2026-11-09T12:00"}
    }

`at` is a time of day on the 24-hour clock. `within` is how many minutes after it
the moment is still true. `repeat` is `daily`, `weekdays` or `once`; a one-off is
removed once it has been said. `said` holds the scheduled moment last used, not
the clock the turn ran at, so a window fires exactly once. Only the documented
keys are kept: anything else is dropped on the next write.
"""

from zrb_nudge.config import (
    DEFAULT_FILE,
    DEFAULT_PREFIX,
    PREFIX_VAR,
    nudge_file,
    prefix,
    setting,
)
from zrb_nudge.schedule.document import (
    load_document,
    parse_document,
    save_document,
    serialize_document,
)
from zrb_nudge.schedule.editing import (
    add_schedule,
    make_free_id,
    remove_schedule,
)
from zrb_nudge.schedule.listing import describe_schedules
from zrb_nudge.schedule.model import (
    DEFAULT_WITHIN,
    REPEATS,
    WEEKEND_START,
    Document,
    Schedule,
)
from zrb_nudge.schedule.occurrence import (
    find_moment,
    find_pending_schedule,
    mark_said,
)
from zrb_nudge.schedule.time_of_day import parse_time_of_day
from zrb_nudge.schedule.validation import make_schedule

# Compatibility names kept for existing callers.
parse_at = parse_time_of_day
document_from = parse_document
document_to = serialize_document
load = load_document
save = save_document
moment = find_moment
pending = find_pending_schedule
free_id = make_free_id
add = add_schedule
describe = describe_schedules


def make(
    id: str,
    at: str,
    message: str,
    within: int = DEFAULT_WITHIN,
    repeat: str = "daily",
) -> Schedule:
    """A compatibility wrapper around `make_schedule`."""
    return make_schedule(id, at, message, within, repeat)


def remove(document: Document, id: str) -> tuple[Document, Schedule]:
    """A compatibility wrapper around `remove_schedule`."""
    return remove_schedule(document, id)

__all__ = [
    "DEFAULT_FILE",
    "DEFAULT_PREFIX",
    "DEFAULT_WITHIN",
    "Document",
    "PREFIX_VAR",
    "REPEATS",
    "Schedule",
    "WEEKEND_START",
    "add",
    "add_schedule",
    "describe",
    "describe_schedules",
    "document_from",
    "document_to",
    "find_moment",
    "find_pending_schedule",
    "free_id",
    "load",
    "load_document",
    "make",
    "make_free_id",
    "make_schedule",
    "mark_said",
    "moment",
    "nudge_file",
    "parse_at",
    "parse_document",
    "parse_time_of_day",
    "pending",
    "prefix",
    "remove",
    "remove_schedule",
    "save",
    "save_document",
    "serialize_document",
    "setting",
]
