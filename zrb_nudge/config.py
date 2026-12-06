"""The settings prefix and the path of the nudge file."""

import os
from pathlib import Path

DEFAULT_FILE = "~/.zrb/nudge.json"
PREFIX_VAR = "_ZRB_ENV_PREFIX"
DEFAULT_PREFIX = "ZRB"


def prefix() -> str:
    """zrb's settings prefix, read from the bare variable zrb keeps it in."""
    return os.getenv(PREFIX_VAR) or DEFAULT_PREFIX


def setting(name: str, default: str) -> str:
    """A nudge setting's value, spelled with the prefix zrb is running under."""
    return os.getenv(f"{prefix()}_NUDGE_{name}", default)


def nudge_file() -> Path:
    """The schedule file, from <PREFIX>_NUDGE_FILE; ~/.zrb/nudge.json by default."""
    return Path(os.path.expanduser(setting("FILE", DEFAULT_FILE)))
