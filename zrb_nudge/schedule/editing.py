"""Adding and removing schedules, and naming one that came without a name."""

from __future__ import annotations

from zrb_nudge.schedule.model import Document, Schedule


def add_schedule(document: Document, entry: Schedule) -> Document:
    """The file with one more schedule, or a ValueError naming the id already in it."""
    if any(other.id == entry.id for other in document.schedules):
        raise ValueError(
            f"there is already a schedule called {entry.id};"
            " remove it first, or give this one another id"
        )
    return Document([*document.schedules, entry], dict(document.said))


def remove_schedule(
    document: Document, schedule_id: str
) -> tuple[Document, Schedule]:
    """The file without that schedule, and the schedule that went.

    A ValueError names the schedules that do exist when the id is unknown.
    """
    for entry in document.schedules:
        if entry.id == schedule_id:
            remaining = [
                other for other in document.schedules if other.id != schedule_id
            ]
            said = {
                name: used
                for name, used in document.said.items()
                if name != schedule_id
            }
            return Document(remaining, said), entry
    known = ", ".join(entry.id for entry in document.schedules) or "none"
    raise ValueError(f"there is no schedule called {schedule_id}; schedules: {known}")


def make_free_id(document: Document, message: str) -> str:
    """A name for a schedule nobody named: its first words, counted up if that is taken."""
    base = _make_base_id(message)
    taken = {entry.id for entry in document.schedules}
    if base not in taken:
        return base
    count = 2
    while f"{base}-{count}" in taken:
        count += 1
    return f"{base}-{count}"


def _make_base_id(message: str) -> str:
    words = "".join(
        character if character.isalnum() else " " for character in message.lower()
    ).split()
    return "-".join(words[:4])[:32] or "nudge"
