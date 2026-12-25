"""zrb-nudge: scheduled reminders for zrb, from a file the agent writes too.

zrb-nudge install [profile]    append the init-module line to your shell profile, and say what it wrote
zrb-nudge uninstall [profile]  take that line and its marker out again
zrb-nudge show                 the schedule file, the schedules in it, and what has been said

The same three are zrb tasks: `zrb nudge install`, `zrb nudge uninstall`, `zrb nudge show`.
"""

import sys
from collections.abc import Callable
from pathlib import Path

from zrb_nudge.commands import (
    INIT_MODULE,
    MARKER,
    CommandError,
    export_line,
    install,
    profile_path,
    show,
    uninstall,
)

__all__ = [
    "INIT_MODULE",
    "MARKER",
    "export_line",
    "install",
    "main",
    "profile_path",
    "show",
    "uninstall",
]

COMMANDS = ("install", "uninstall", "show")
PROFILE_COMMANDS = {"install": install, "uninstall": uninstall}


def main() -> None:
    status = _run(sys.argv[1:])
    if status:
        sys.exit(status)


def _run(args: list[str]) -> int:
    """Run one command, print what it returns, and answer with the exit status."""
    command = args[0] if args else ""
    rest = args[1:]
    if command in ("-h", "--help", "help"):
        print(__doc__)
    elif command == "init-path":
        return _say_init_path_is_gone()
    elif command in PROFILE_COMMANDS and len(rest) <= 1:
        return _say(PROFILE_COMMANDS[command], _profile_from(rest))
    elif command == "show" and not rest:
        return _say(show)
    elif command in COMMANDS:
        print(__doc__, file=sys.stderr)
        return 1
    else:
        print(__doc__)
    return 0


def _say(work: Callable[..., str], *args: object) -> int:
    """Print what the command returns: its words on stdout, a refusal on stderr."""
    try:
        print(work(*args))
    except CommandError as refusal:
        print(refusal, file=sys.stderr)
        return 1
    return 0


def _say_init_path_is_gone() -> int:
    """Warn on stderr and exit 2, so `export X="...:$(zrb-nudge init-path)"` captures nothing."""
    print(
        "zrb-nudge: `init-path` is gone. Load this package as an init module instead:\n"
        f"  {export_line()}",
        file=sys.stderr,
    )
    return 2


def _profile_from(rest: list[str]) -> Path:
    return Path(rest[0]).expanduser() if rest else profile_path()


if __name__ == "__main__":
    main()
