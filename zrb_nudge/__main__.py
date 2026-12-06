"""The `zrb-nudge` entry point, and the commands it exposes."""

from zrb_nudge.commands.cli import main
from zrb_nudge.commands.install import (
    INIT_SCRIPT,
    MARKER,
    export_line,
    install,
    profile_path,
    uninstall,
)
from zrb_nudge.commands.show import show

__all__ = [
    "INIT_SCRIPT",
    "MARKER",
    "export_line",
    "install",
    "main",
    "profile_path",
    "show",
    "uninstall",
]

if __name__ == "__main__":
    main()
