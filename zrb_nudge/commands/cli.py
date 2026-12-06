"""zrb-nudge: scheduled reminders for zrb, from a file the agent writes too.

zrb-nudge init-path            the file to add to ZRB_INIT_SCRIPTS
zrb-nudge install [profile]    append that export line to your shell profile, and say what it wrote
zrb-nudge uninstall [profile]  take the line out again
zrb-nudge show                 the schedule file, the schedules in it, and what has been said
"""

import sys
from pathlib import Path

from zrb_nudge.commands.install import (
    INIT_SCRIPT,
    install,
    profile_path,
    uninstall,
)
from zrb_nudge.commands.show import show

COMMANDS = ("init-path", "install", "uninstall", "show")
PROFILE_COMMANDS = {"install": install, "uninstall": uninstall}


def main() -> None:
    args = sys.argv[1:]
    command = args[0] if args else ""
    rest = args[1:]
    if command in ("-h", "--help", "help"):
        print(__doc__)
    elif command == "init-path" and not rest:
        print(INIT_SCRIPT)
    elif command in PROFILE_COMMANDS and len(rest) <= 1:
        PROFILE_COMMANDS[command](_profile_from(rest))
    elif command == "show" and not rest:
        show()
    elif command in COMMANDS:
        sys.exit(__doc__)
    else:
        print(__doc__)


def _profile_from(rest: list[str]) -> Path:
    return Path(rest[0]).expanduser() if rest else profile_path()
