"""The `zrb-nudge` command line's commands.

`install` and `uninstall` add and take away the init-module line in a shell profile;
`show` prints the schedule file. A command returns what it has to say and raises
`CommandError` for the one thing it cannot say by returning.
"""

import os
import re
from pathlib import Path

from zrb_nudge import config, schedule


class CommandError(Exception):
    """A command that will not do its job, and the sentence that says why.

    A command returns what it has to say; this is the one thing it cannot say by
    returning. The console script prints the sentence on stderr and exits 1, and
    the zrb task fails with it, so both report a refusal the same way.
    """


INIT_MODULE = "zrb_nudge"
# The module this package was before the package became the entry point itself. zrb
# cannot import the name now -- there is no `zrb_init` module in it any more -- so
# `uninstall` still finds a profile carrying it and `install` refuses to sit beside it.
OLD_INIT_MODULE = "zrb_nudge.zrb_init"
# A line is ours when it assigns one of the two variables to this package, in the
# form `install` writes or the form it replaced: `export X_INIT_MODULES=...<module>`
# or `export X_INIT_SCRIPTS=...<prefix>/zrb_nudge/zrb_init.py`. Anything looser would
# delete a line that only mentions either -- an `echo`, a `printf` -- from somebody's
# profile. The old value's directory is not known here, since the line a pipx install
# wrote names a site-packages path this checkout never sees, so only its tail is read.
# Each module name is matched as a whole element, so `zrb_nudge.zrb_side` and a module
# called `zrb_nudge_extra` are neither one taken for ours.
_ASSIGNS_MODULE = re.compile(r"^\s*(?:export\s+)?\w*_INIT_MODULES=")
_MODULE_ELEMENT = re.compile(rf"(?<![\w.]){re.escape(INIT_MODULE)}(?![\w.])")
_OLD_MODULE_ELEMENT = re.compile(rf"(?<![\w.]){re.escape(OLD_INIT_MODULE)}(?![\w.])")
_OLD_PATH = re.compile(r"(?<![\w])zrb_nudge[\\/]zrb_init\.py(?![\w.])")
# A dotted name that is not this package belongs to another module, so a list holding
# one is the user's to edit. `$ZRB_INIT_MODULES` has no dot, so the expansion in the
# line install writes is not mistaken for one.
_OTHER_MODULE = re.compile(r"(?<![\w.$])[A-Za-z_]\w*(?:\.\w+)+(?![\w])")
MARKER = "# zrb-nudge: the nudge trigger and its tools, in every zrb chat"


def install(profile: Path) -> str:
    """Append the export line to the profile, once: a second run says so and writes nothing."""
    if os.name == "nt":
        raise CommandError(
            "this writes a POSIX shell line; on Windows set "
            f"{config.prefix()}_INIT_MODULES to {INIT_MODULE} by hand"
        )
    text = profile.read_text(encoding="utf-8") if profile.exists() else ""
    if _has_line(text, _is_old_line):
        raise CommandError(
            f"{profile} still loads zrb-nudge by path. Run `zrb-nudge uninstall` first."
        )
    if _has_line(text, _is_old_module_line):
        raise CommandError(
            f"{profile} still loads zrb-nudge as {OLD_INIT_MODULE}, a module this release "
            "no longer has. Run `zrb-nudge uninstall` first."
        )
    if _has_line(text, _loads_here):
        return f"{profile} already loads this package; nothing changed."
    ending = "" if not text or text.endswith("\n") else "\n"
    profile.parent.mkdir(parents=True, exist_ok=True)
    profile.write_text(f"{text}{ending}{MARKER}\n{export_line()}\n", encoding="utf-8")
    return (
        f"Wrote to {profile}:\n  {export_line()}\n"
        f"Open a new shell, or run: source {profile}\n"
        f"Schedules live in {config.nudge_file()}; `zrb-nudge show` reads it."
    )


def uninstall(profile: Path) -> str:
    """Remove the marker and either form of the line, leaving every other line.

    An old path line shared with another package keeps that package's paths: dropping the
    whole line would stop them loading too, so only this package's entry goes. A module
    list shared with another package is the user's to edit: it stays as it is and the entry
    is named.
    """
    if not profile.exists():
        return f"{profile} is not there; nothing to remove."
    text = profile.read_text(encoding="utf-8")
    lines = text.splitlines()
    kept: list[str] = []
    removed = 0
    trimmed: list[str] = []
    stuck: list[str] = []
    for line in lines:
        if line == MARKER or (_loads_here(line) and not _others_beside(line)):
            removed += 1
        elif _is_old_line(line):
            without = _without_our_path(line)
            if without is None:
                removed += 1
            elif without == line:
                stuck.append(line)
                kept.append(line)
            else:
                trimmed.append(without)
                kept.append(without)
        else:
            kept.append(line)
    said: list[str] = []
    if removed or trimmed:
        profile.write_text(
            "\n".join(kept) + ("\n" if text.endswith("\n") else ""), encoding="utf-8"
        )
        said.append(f"Took this package out of {profile}. Open a new shell to be rid of it.")
    for line in trimmed:
        said.append(
            f"Kept the rest of this line in {profile}, without this package's path:\n  {line}"
        )
    if stuck:
        said.append(f"Left this line in {profile} alone:\n  {stuck[0]}")
        said.append("Take the zrb_nudge/zrb_init.py path out of it by hand to stop loading it.")
        raise CommandError("\n".join(said))  # it still loads, and only the user can edit their line
    # A line that loads other modules too is the user's list, not one to drop whole:
    # leave it and name the entry to take out rather than delete the rest of it.
    beside = [line for line in kept if _loads_here(line)]
    if beside:
        said.append(f"Still in {profile}, beside other modules:\n  {beside[0]}")
        said.append(f"Take {_our_entry(beside[0])} out of that line to stop loading it.")
        raise CommandError("\n".join(said))  # it still loads, and only the user can edit their list
    if not (removed or trimmed):
        return f"{profile} does not load this package; nothing changed."
    return "\n".join(said)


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


def show() -> str:
    """The schedule file, what is scheduled, and what has already been said."""
    path = config.nudge_file()
    try:
        document = schedule.load_document(path)
    except ValueError as error:
        raise CommandError(str(error)) from error
    return f"{path}\n{schedule.describe_schedules(document)}\n{_said_line(document.said)}"


def _said_line(said: dict[str, str]) -> str:
    if not said:
        return "Nothing said yet."
    return "Said: " + ", ".join(
        f"{name} ({used})" for name, used in sorted(said.items())
    )


def _has_line(text: str, is_it) -> bool:
    return any(is_it(line) for line in text.splitlines())


def _old_variable() -> str:
    """The variable the old path form of this package was written to, under this prefix."""
    return f"{config.prefix()}_INIT_SCRIPTS"


def _is_old_line(line: str) -> bool:
    """A line that still loads this package as a file, which zrb would run twice.

    Only this prefix's variable counts: another white-labeled zrb's old line is that
    environment's to migrate, and refusing here would block the line this one needs.
    """
    assigns = re.match(
        rf"^\s*(?:export\s+)?{re.escape(_old_variable())}=", line
    ) is not None
    return (
        assigns
        and _OLD_PATH.search(line) is not None
        and not line.lstrip().startswith("#")
    )


def _is_old_module_line(line: str) -> bool:
    """A line that loads this package under the module name an older release gave it.

    Only this prefix's variable counts, for the reason the old path line is read that
    way: another white-labeled zrb's list is that environment's to migrate, and
    refusing here would block the line this one needs.
    """
    variable = f"{config.prefix()}_INIT_MODULES"
    assigns = re.match(rf"^\s*(?:export\s+)?{re.escape(variable)}=", line) is not None
    return (
        assigns
        and _OLD_MODULE_ELEMENT.search(line) is not None
        and not line.lstrip().startswith("#")
    )


def _names_module(line: str) -> bool:
    """A line that loads this package by module name, in either variable form.

    The name it has now and the one an older release gave it both load this package, so
    a profile written by that release is still this package's line to take away.
    """
    return (
        _ASSIGNS_MODULE.search(line) is not None
        and _MODULE_ELEMENT.search(line) is not None
        and not line.lstrip().startswith("#")
    ) or _is_old_module_line(line)


def _loads_here(line: str) -> bool:
    """A line that loads this package into the zrb running now, by its own prefix."""
    variable = f"{config.prefix()}_INIT_MODULES"
    assigns = re.match(rf"^\s*(?:export\s+)?{re.escape(variable)}=", line) is not None
    return assigns and _names_module(line)


def _others_beside(line: str) -> bool:
    """Whether the line loads another module too, which is the user's list, not ours."""
    ours = (INIT_MODULE, OLD_INIT_MODULE)
    return any(name not in ours for name in _OTHER_MODULE.findall(line))


def _our_entry(line: str) -> str:
    """This package's name on `line`: the one it has now, else the one it used to have."""
    return INIT_MODULE if _MODULE_ELEMENT.search(line) else OLD_INIT_MODULE


def _old_entries(value: str, variable: str) -> list[str]:
    """The entries of an old `<PREFIX>_INIT_SCRIPTS` value, the leading expansion kept whole.

    `"$VAR:/a.py:/b.py"` and `"${VAR:/a.py:/b.py"` both mean "whatever was there, then
    these": the expansion is one entry, not something to split on its colon.
    """
    head, rest = "", value
    if value.startswith("${"):
        close = value.find("}")
        if close == -1:  # an append written without its brace: `${VAR:/a.py`
            head, _, rest = value.partition(":")
        else:
            head, rest = value[: close + 1], value[close + 1 :]
    elif value.startswith("$"):
        whole = re.match(r"\$\w+", value)
        if whole is not None:
            head, rest = whole.group(0), value[whole.end() :]
    rest = rest[1:] if rest.startswith(":") else rest
    entries = [entry for entry in rest.split(":") if entry]
    return ([head] if head else []) + entries


def _is_own_expansion(entry: str, variable: str) -> bool:
    """Whether an entry only means whatever this variable already held."""
    pattern = rf"\${{?{re.escape(variable)}(?::[+-][^}}]*)?\}}?"
    return re.fullmatch(pattern, entry) is not None


def _without_our_path(line: str) -> str | None:
    """The old path line with this package's path taken out; None when nothing else is left.

    A shared assignment is not ours to delete whole: `$VAR:/opt/company/tasks.py:
    /.../zrb_nudge/zrb_init.py` also loads somebody else's file, and dropping the line
    would stop that too. So only our entry goes. A line that cannot be read safely -- a
    comment riding on the value, a quote that never closes -- comes back unchanged, for
    the caller to leave alone and name.
    """
    assignment = re.match(
        rf"^(\s*(?:export\s+)?{re.escape(_old_variable())}=)(.*)$", line
    )
    if assignment is None:
        return line
    value = assignment.group(2).strip()
    if "#" in value:
        return line
    quote = value[0] if value[:1] in ("'", '"') else ""
    if quote and not value.endswith(quote):
        return line
    variable = assignment.group(1).split()[-1].rstrip("=")
    entries = _old_entries(value[1:-1] if quote else value, variable)
    kept = [entry for entry in entries if _OLD_PATH.search(entry) is None]
    if len(kept) == len(entries):
        return line  # no entry of ours after all: not this function's to change
    if not kept or all(_is_own_expansion(entry, variable) for entry in kept):
        return None
    return f'{assignment.group(1)}"{":".join(kept)}"'
