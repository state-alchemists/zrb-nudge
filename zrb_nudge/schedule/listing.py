"""The schedules as a person reads them."""

from zrb_nudge.schedule.model import Document


def describe_schedules(document: Document) -> str:
    """The schedules, one per line, for whoever has to decide what to change."""
    if not document.schedules:
        return "No schedules."
    lines = ["Schedules:"]
    for entry in sorted(
        document.schedules, key=lambda item: (item.minutes_into_day, item.id)
    ):
        lines.append(
            f"- {entry.id} at {entry.at}, {entry.repeat}, "
            f"within {entry.within} min: {entry.message}"
        )
    return "\n".join(lines)
