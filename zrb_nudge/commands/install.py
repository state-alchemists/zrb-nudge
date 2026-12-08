"""The commands that add and remove the init-module line in a shell profile."""

import os
import re
import sys
from pathlib import Path

from zrb_nudge import config

INIT_MODULE = "zrb_nudge.zrb_init"
# The variable the old line assigned to, and the path it named: this package's file,
# under whatever directory it was installed in. The path is matched by its tail,
# because the line a pipx install wrote names a site-packages path this checkout never
# sees. Both are read to tell a profile that still loads this package by path from one
# that has moved to the module, and to take the old line out again.
OLD_INIT_VARIABLE = "_INIT_SCRIPTS"
_OLD_PATH = re.compile(r"(?<![\w])zrb_nudge[\\/]zrb_init\.py(?![\w])")
# Our module as a whole name, so a line naming somebody else's `zrb_nudge.zrb_init_*`
# is not mistaken for ours and deleted.
_MODULE = re.compile(rf"(?<![\w.]){re.escape(INIT_MODULE)}(?![\w])")
MARKER = "# zrb-nudge: the nudge trigger and its tools, in every zrb chat"


def install(profile: Path) -> None:
    """Append the export line to the profile, once: a second run says so and writes nothing."""
    if os.name == "nt":
        sys.exit(
            "this writes a POSIX shell line; on Windows set "
            f"{config.prefix()}_INIT_MODULES to {INIT_MODULE} by hand"
        )
    text = profile.read_text(encoding="utf-8") if profile.exists() else ""
    if _has_old_line(text):
        sys.exit(f"{profile} still loads zrb-nudge by path. Run `zrb-nudge uninstall` first.")
    if _has_module_line(text):
        print(f"{profile} already loads this package; nothing changed.")
        return
    ending = "" if not text or text.endswith("\n") else "\n"
    profile.parent.mkdir(parents=True, exist_ok=True)
    profile.write_text(f"{text}{ending}{MARKER}\n{export_line()}\n", encoding="utf-8")
    print(
        f"Wrote to {profile}:\n  {export_line()}\n"
        f"Open a new shell, or run: source {profile}"
    )
    print(f"Schedules live in {config.nudge_file()}; `zrb-nudge show` reads it.")


def uninstall(profile: Path) -> None:
    """Remove the marker and either form of the line, leaving every other line."""
    if not profile.exists():
        print(f"{profile} is not there; nothing to remove.")
        return
    text = profile.read_text(encoding="utf-8")
    lines = text.splitlines()
    kept = [
        line
        for line in lines
        if line != MARKER and not _is_old_line(line) and not _is_module_line(line)
    ]
    if kept == lines:
        print(f"{profile} does not load this package; nothing changed.")
        return
    profile.write_text(
        "\n".join(kept) + ("\n" if text.endswith("\n") else ""), encoding="utf-8"
    )
    print(f"Removed this package's line from {profile}. Open a new shell to be rid of it.")


def export_line() -> str:
    """The shell line that loads this package into zrb, by module name."""
    variable = f"{config.prefix()}_INIT_MODULES"
    return f'export {variable}="${{{variable}:+${variable},}}{INIT_MODULE}"'


def profile_path() -> Path:
    """The file `install` writes to: <PREFIX>_NUDGE_PROFILE, else the one this shell reads."""
    override = config.setting("PROFILE", "").strip()
    if override:
        return Path(os.path.expanduser(override))
    shell = os.path.basename(os.environ.get("SHELL", ""))
    if "zsh" in shell:
        return Path.home() / ".zshrc"
    if "bash" in shell:
        return Path.home() / ".bashrc"
    return Path.home() / ".profile"


def _has_old_line(text: str) -> bool:
    return any(_is_old_line(line) for line in text.splitlines())


def _has_module_line(text: str) -> bool:
    return any(_is_module_line(line) for line in text.splitlines())


def _is_old_line(line: str) -> bool:
    """A line that still loads this package as a file, which zrb would run twice."""
    return (
        OLD_INIT_VARIABLE in line
        and _OLD_PATH.search(line) is not None
        and not line.lstrip().startswith("#")
    )


def _is_module_line(line: str) -> bool:
    """A line that loads this package by module name, in either variable form."""
    return (
        "_INIT_MODULES" in line
        and _MODULE.search(line) is not None
        and not line.lstrip().startswith("#")
    )
