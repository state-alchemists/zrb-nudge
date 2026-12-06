"""The commands that add and remove the init-script line in a shell profile."""

import os
import sys
from pathlib import Path

from zrb_nudge import config

INIT_SCRIPT = (Path(__file__).parent.parent / "zrb_init.py").resolve()
MARKER = "# zrb-nudge: the nudge trigger and its tools, in every zrb chat"


def install(profile: Path) -> None:
    """Append the export line to the profile, once: a second run says so and writes nothing."""
    if os.name == "nt":
        sys.exit(
            "this writes a POSIX shell line; on Windows set "
            f"{config.prefix()}_INIT_SCRIPTS to {INIT_SCRIPT} by hand"
        )
    text = profile.read_text(encoding="utf-8") if profile.exists() else ""
    if _has_init_script_line(text):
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
    """Remove the marker and the line that names this package, leaving every other line."""
    if not profile.exists():
        print(f"{profile} is not there; nothing to remove.")
        return
    text = profile.read_text(encoding="utf-8")
    lines = text.splitlines()
    kept = [line for line in lines if line != MARKER and not _is_init_script_line(line)]
    if kept == lines:
        print(f"{profile} does not load this package; nothing changed.")
        return
    profile.write_text(
        "\n".join(kept) + ("\n" if text.endswith("\n") else ""), encoding="utf-8"
    )
    print(f"Removed this package's line from {profile}. Open a new shell to be rid of it.")


def export_line() -> str:
    """The shell line that loads this package into zrb."""
    variable = f"{config.prefix()}_INIT_SCRIPTS"
    return f'export {variable}="${variable}:{INIT_SCRIPT}"'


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


def _has_init_script_line(text: str) -> bool:
    return any(_is_init_script_line(line) for line in text.splitlines())


def _is_init_script_line(line: str) -> bool:
    return str(INIT_SCRIPT) in line and not line.lstrip().startswith("#")
