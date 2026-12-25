"""The `show` command."""

from zrb_nudge import config, schedule
from zrb_nudge.commands import Refused


def show() -> str:
    """The schedule file, what is scheduled, and what has already been said."""
    path = config.nudge_file()
    try:
        document = schedule.load_document(path)
    except ValueError as error:
        raise Refused(str(error)) from error
    return f"{path}\n{schedule.describe_schedules(document)}\n{_said_line(document.said)}"


def _said_line(said: dict[str, str]) -> str:
    if not said:
        return "Nothing said yet."
    return "Said: " + ", ".join(
        f"{name} ({used})" for name, used in sorted(said.items())
    )
