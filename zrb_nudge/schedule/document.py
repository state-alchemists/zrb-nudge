"""Reading and writing the nudge file."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from zrb_nudge.schedule.model import DEFAULT_WITHIN, Document, Schedule
from zrb_nudge.schedule.validation import make_schedule


def parse_document(data: object, source: str = "the nudge file") -> Document:
    """The schedules and ledger in a decoded file, or a ValueError naming what is wrong."""
    if not isinstance(data, dict):
        raise ValueError(f"{source} is not a JSON object; fix it or move it aside")
    schedules = _parse_schedules(data.get("schedules", []), source)
    said = _parse_said(data.get("said", {}), source)
    return Document(schedules, said)


def serialize_document(document: Document) -> dict:
    """The file's shape, for json.dumps."""
    return {
        "schedules": [
            {
                "id": entry.id,
                "at": entry.at,
                "within": entry.within,
                "repeat": entry.repeat,
                "message": entry.message,
            }
            for entry in document.schedules
        ],
        "said": dict(document.said),
    }


def load_document(path: Path) -> Document:
    """The file's schedules and ledger.

    A missing file is empty, not an error; one that is not ours is an error,
    because writing over it would lose what somebody meant.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return Document()
    except OSError as error:
        raise ValueError(f"{path} could not be read: {error}") from None
    return parse_document(_decode_json(text, path), str(path))


def save_document(path: Path, document: Document) -> None:
    """Write the file whole and move it into place.

    A half-written file would read as a day with nothing said, and start over.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    half = path.with_name(f"{path.name}.new")
    half.write_text(
        json.dumps(serialize_document(document), indent=2) + "\n", encoding="utf-8"
    )
    half.replace(path)


def _parse_schedules(entries: object, source: str) -> list[Schedule]:
    if not isinstance(entries, list):
        raise ValueError(f"{source}: schedules must be a list")
    schedules = [
        _parse_schedule(entry, index, source)
        for index, entry in enumerate(entries, start=1)
    ]
    _reject_duplicate_ids(schedules, source)
    return schedules


def _parse_schedule(entry: object, index: int, source: str) -> Schedule:
    if not isinstance(entry, dict):
        raise ValueError(f"{source}: schedule {index} is not an object")
    try:
        return make_schedule(
            entry["id"],
            entry["at"],
            entry["message"],
            entry.get("within", DEFAULT_WITHIN),
            entry.get("repeat", "daily"),
        )
    except KeyError as missing:
        raise ValueError(
            f"{source}: schedule {index} has no {missing.args[0]}"
        ) from None
    except ValueError as error:
        raise ValueError(f"{source}: schedule {index}: {error}") from None


def _reject_duplicate_ids(schedules: list[Schedule], source: str) -> None:
    counts = Counter(entry.id for entry in schedules)
    repeated = sorted(name for name, count in counts.items() if count > 1)
    if repeated:
        raise ValueError(
            f"{source}: more than one schedule is called {', '.join(repeated)}"
        )


def _parse_said(said: object, source: str) -> dict[str, str]:
    if not isinstance(said, dict) or not all(
        isinstance(moment, str) for moment in said.values()
    ):
        raise ValueError(f"{source}: said must map a schedule id to the moment it used")
    return dict(said)


def _decode_json(text: str, path: Path) -> object:
    try:
        return json.loads(text)
    except ValueError as error:
        raise ValueError(f"{path} is not JSON ({error}); fix it or move it aside") from None
