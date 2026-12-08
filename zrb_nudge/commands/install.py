"""The commands that add and remove the init-module line in a shell profile."""

import os
import re
import sys
from pathlib import Path

from zrb_nudge import config

INIT_MODULE = "zrb_nudge.zrb_init"
# A line is ours when it assigns one of the two variables to this package, in the
# form `install` writes or the form it replaced: `export X_INIT_MODULES=...<module>`
# or `export X_INIT_SCRIPTS=...<prefix>/zrb_nudge/zrb_init.py`. Anything looser would
# delete a line that only mentions either -- an `echo`, a `printf` -- from somebody's
# profile. The old value's directory is not known here, since the line a pipx install
# wrote names a site-packages path this checkout never sees, so only its tail is read.
# The module is matched as a whole element, so a different module called
# `zrb_nudge.zrb_init_something` is not taken for ours.
_ASSIGNS_MODULE = re.compile(r"^\s*(?:export\s+)?\w*_INIT_MODULES=")
_MODULE_ELEMENT = re.compile(rf"(?<![\w.]){re.escape(INIT_MODULE)}(?![\w.])")
_ASSIGNS_OLD = re.compile(r"^\s*(?:export\s+)?\w*_INIT_SCRIPTS=")
_OLD_PATH = re.compile(r"(?<![\w])zrb_nudge[\\/]zrb_init\.py(?![\w.])")
# A dotted name that is not this package belongs to another module, so a list holding
# one is the user's to edit. `$ZRB_INIT_MODULES` has no dot, so the expansion in the
# line install writes is not mistaken for one.
_OTHER_MODULE = re.compile(r"(?<![\w.$])[A-Za-z_]\w*(?:\.\w+)+(?![\w])")
MARKER = "# zrb-nudge: the nudge trigger and its tools, in every zrb chat"


def install(profile: Path) -> None:
    """Append the export line to the profile, once: a second run says so and writes nothing."""
    if os.name == "nt":
        sys.exit(
            "this writes a POSIX shell line; on Windows set "
            f"{config.prefix()}_INIT_MODULES to {INIT_MODULE} by hand"
        )
    text = profile.read_text(encoding="utf-8") if profile.exists() else ""
    if _has_line(text, _is_old_line):
        sys.exit(f"{profile} still loads zrb-nudge by path. Run `zrb-nudge uninstall` first.")
    if _has_line(text, _loads_here):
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
    kept = [line for line in lines if not _is_ours_to_remove(line)]
    if kept != lines:
        profile.write_text(
            "\n".join(kept) + ("\n" if text.endswith("\n") else ""), encoding="utf-8"
        )
        print(f"Removed this package's line from {profile}. Open a new shell to be rid of it.")
    # A line that loads other modules too is the user's list, not one to drop whole:
    # leave it and name the entry to take out rather than delete the rest of it.
    beside = [line for line in kept if _names_module(line)]
    if beside:
        print(f"Still in {profile}, beside other modules:\n  {beside[0]}")
        print(f"Take {INIT_MODULE} out of that line to stop loading it.")
        sys.exit(1)  # it still loads, and only the user can edit their own list
    if kept == lines:
        print(f"{profile} does not load this package; nothing changed.")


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


def _has_line(text: str, is_it) -> bool:
    return any(is_it(line) for line in text.splitlines())


def _is_old_line(line: str) -> bool:
    """A line that still loads this package as a file, which zrb would run twice."""
    return (
        _ASSIGNS_OLD.search(line) is not None
        and _OLD_PATH.search(line) is not None
        and not line.lstrip().startswith("#")
    )


def _names_module(line: str) -> bool:
    """A line that loads this package by module name, in either variable form."""
    return (
        _ASSIGNS_MODULE.search(line) is not None
        and _MODULE_ELEMENT.search(line) is not None
        and not line.lstrip().startswith("#")
    )


def _loads_here(line: str) -> bool:
    """A line that loads this package into the zrb running now, by its own prefix."""
    variable = f"{config.prefix()}_INIT_MODULES"
    assigns = re.match(rf"^\s*(?:export\s+)?{re.escape(variable)}=", line) is not None
    return assigns and _names_module(line)


def _others_beside(line: str) -> bool:
    """Whether the line loads another module too, which is the user's list, not ours."""
    return any(name != INIT_MODULE for name in _OTHER_MODULE.findall(line))


def _is_ours_to_remove(line: str) -> bool:
    """A line uninstall takes away whole: the marker, the old path line, or ours alone."""
    return (
        line == MARKER
        or _is_old_line(line)
        or (_names_module(line) and not _others_beside(line))
    )
