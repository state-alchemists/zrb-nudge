"""The trigger that offers a turn for a due, unsaid moment."""

from __future__ import annotations

import asyncio
import datetime

from zrb_nudge import settings
from zrb_nudge.compat import InputProvenance, TriggerInput
from zrb_nudge.schedule import (
    Schedule,
    find_pending_schedule,
    load_document,
    mark_said,
    save_document,
)


async def watch_nudges():
    """A turn offered when a moment in the file is due and unsaid, one moment per look.

    The rules cost nothing -- a file read -- so they run every NUDGE_SECONDS; the turn they
    start is where the model decides how to say it in its own words. The moment is written
    down before the turn starts, so an error, a restart, or two zrb processes reading the
    same file cannot say the same thing twice. Earliest first, and one per look: three
    reminders due at once arrive as three turns rather than one wall of text.
    """
    if settings.NUDGE == "off":
        return
    while True:
        await asyncio.sleep(settings.SECONDS)
        now = get_now()
        try:
            document = load_document(settings.FILE)
            due = find_pending_schedule(document, now)
            if due is None:
                continue
            entry, start = due
            save_document(settings.FILE, mark_said(document, entry, start))
        except (OSError, ValueError) as error:
            warn_once(error)
            continue
        yield make_nudge_input(entry, start)


def make_nudge_input(entry: Schedule, start: datetime.datetime) -> TriggerInput:
    """The turn a due moment starts: the reminder, then what to do with it."""
    text = f"[SYSTEM NUDGE {start:%H:%M}, not typed by the user] {entry.message}"
    instruction = settings.PROMPT.replace(
        "{nothing_to_say}", settings.NOTHING_TO_SAY
    ).strip()
    if instruction:
        text += f" {instruction}"
    return TriggerInput(
        text=text,
        source=InputProvenance("nudge", modality="text"),
    )


def get_now() -> datetime.datetime:
    return datetime.datetime.now()


def warn_once(error: BaseException) -> None:
    """Say what is wrong once per distinct problem: a bad file must not print every minute."""
    global _last_warning
    message = f"zrb-nudge: not nudging: {error}"
    if message != _last_warning:
        print(message)
        _last_warning = message


nudge_watch = watch_nudges

_last_warning = ""
