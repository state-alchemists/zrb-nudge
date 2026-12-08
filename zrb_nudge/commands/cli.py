"""zrb-nudge: scheduled reminders for zrb, from a file the agent writes too.

zrb-nudge install [profile]    append the init-module line to your shell profile, and say what it wrote
zrb-nudge uninstall [profile]  take that line and its marker out again
zrb-nudge show                 the schedule file, the schedules in it, and what has been said
"""

import sys
from pathlib import Path

from zrb_nudge.commands.install import (
    export_line,
    install,
    profile_path,
    uninstall,
)
from zrb_nudge.commands.show import show

COMMANDS = ("install", "uninstall", "show")
PROFILE_COMMANDS = {"install": install, "uninstall": uninstall}


def main() -> None:
    args = sys.argv[1:]
    command = args[0] if args else ""
    rest = args[1:]
    if command in ("-h", "--help", "help"):
        print(__doc__)
    elif command == "init-path":
        _say_init_path_is_gone()
    elif command in PROFILE_COMMANDS and len(rest) <= 1:
        PROFILE_COMMANDS[command](_profile_from(rest))
    elif command == "show" and not rest:
        show()
    elif command in COMMANDS:
        sys.exit(__doc__)
    else:
        print(__doc__)


def _say_init_path_is_gone() -> None:
    """Warn on stderr and exit 2, so `export X="...:$(zrb-nudge init-path)"` captures nothing."""
    print(
        "zrb-nudge: `init-path` is gone. Load this package as an init module instead:\n"
        f"  {export_line()}",
        file=sys.stderr,
    )
    sys.exit(2)


def _profile_from(rest: list[str]) -> Path:
    return Path(rest[0]).expanduser() if rest else profile_path()
