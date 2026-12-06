"""The `show` command."""

import sys

from zrb_nudge import config, schedule


def show() -> None:
    """The schedule file, what is scheduled, and what has already been said."""
    path = config.nudge_file()
    print(path)
    try:
        document = schedule.load_document(path)
    except ValueError as error:
        sys.exit(str(error))
    print(schedule.describe_schedules(document))
    print(_said_line(document.said))


def _said_line(said: dict[str, str]) -> str:
    if not said:
        return "Nothing said yet."
    return "Said: " + ", ".join(
        f"{name} ({used})" for name, used in sorted(said.items())
    )
