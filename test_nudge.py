"""The nudge file, the two tools that write it, and the trigger that reads it.

Read as a checklist, the way zrb's tests are: what a schedule means, what has
been said, what happens when the file is hand-edited or broken, and that the CLI
writes its one line to a profile and takes it away again.
"""

import asyncio
import contextlib
import datetime
import io
import json
import os
import sys
import tempfile
from pathlib import Path

from zrb_nudge import __main__ as cli
from zrb_nudge import schedule

# A time of day is minutes into the day, and a time that is not one is refused by name.
assert schedule.parse_at("12:30") == 12 * 60 + 30
assert schedule.parse_at(" 7:05 ") == 7 * 60 + 5
assert schedule.parse_at("24:00") == 24 * 60  # the end of the day, not an hour in it
for unreadable in ("noon", "12", "25:00", "12:60", "12:30:45", "", "12:-1"):
    try:
        schedule.parse_at(unreadable)
    except ValueError as error:
        assert "12:30" in str(error), error
    else:
        raise AssertionError(f"{unreadable!r} was accepted as a time")

# A schedule is normalized where it is made, so the file says one thing per entry:
# 9:05 is written the way a clock reads, and anything the trigger could not act on
# is refused rather than stored and discovered later.
entry = schedule.make("lunch", "9:5", "  It is lunchtime.  ", 90, " DAILY ")
assert (entry.at, entry.message, entry.within, entry.repeat) == (
    "09:05",
    "It is lunchtime.",
    90,
    "daily",
)
assert entry.minutes == 9 * 60 + 5
assert schedule.make("x", "23:59", "m").minutes == 23 * 60 + 59
for refused in (
    ("", "12:00", "m", 120, "daily"),  # no name
    ("x", "12:00", "  ", 120, "daily"),  # nothing to say
    ("x", "12:00", "m", 120, "hourly"),  # a repeat the trigger cannot act on
    ("x", "12:00", "m", 0, "daily"),  # a window that never opens
    ("x", "12:00", "m", -5, "daily"),
    ("x", "12:00", "m", True, "daily"),  # a bool is not a number of minutes
    ("x", "12:00", "m", 1.5, "daily"),
):
    try:
        schedule.make(*refused)  # type: ignore[arg-type] -- the shapes it must refuse
    except ValueError as error:
        assert any(
            word in str(error) for word in ("id", "message", "within", "repeat", "at")
        ), error
    else:
        raise AssertionError(f"{refused!r} was accepted")

# Which days a window opens on: daily and once every day (a one-off stops by being
# removed), weekdays Monday to Friday.
monday, saturday = datetime.date(2026, 11, 9), datetime.date(2026, 11, 14)
assert monday.weekday() == 0 and saturday.weekday() == schedule.WEEKEND_START
daily = schedule.make("daily", "12:00", "m")
weekdays = schedule.make("weekdays", "12:00", "m", repeat="weekdays")
once = schedule.make("once", "12:00", "m", repeat="once")
assert daily.starts_on(saturday) and weekdays.starts_on(monday) and once.starts_on(saturday)
assert not weekdays.starts_on(saturday)


def clock(hour, minute=0, day=9):
    return datetime.datetime(2026, 11, day, hour, minute)


# The moment a schedule is about is the time it names, and it stays true for its window:
# a zrb started at 12:40 still says the 12:00 lunch, and at 14:05 it does not.
assert schedule.moment(daily, clock(11, 59)) is None
assert schedule.moment(daily, clock(12)) == clock(12)
assert schedule.moment(daily, clock(13, 59)) == clock(12)
assert schedule.moment(daily, clock(14)) is None
# A window that runs past midnight is yesterday's moment, not a new one: 23:30 with
# 60 minutes is still open at 00:15, and it is still 23:30.
bed = schedule.make("bed", "23:30", "Go to bed.", within=60)
assert schedule.moment(bed, clock(0, 15, day=10)) == clock(23, 30, day=9)
assert schedule.moment(bed, clock(0, 30, day=10)) is None  # the window closes at 00:30
# A weekday window does not open on a weekend, so Saturday's 12:00 is nothing.
assert schedule.moment(weekdays, clock(12, 30, day=14)) is None
assert schedule.moment(weekdays, clock(12, 30, day=13)) == clock(12, day=13)

# What is pending is the earliest due and unsaid moment. The ledger holds the moment
# that was used, so the same window cannot fire twice, while the next day's can.
document = schedule.Document([daily, bed])
assert schedule.pending(document, clock(11)) is None
assert schedule.pending(document, clock(12, 30)) == (daily, clock(12))
used = schedule.mark_said(document, daily, clock(12))
assert used.said == {"daily": "2026-11-09T12:00"}
assert schedule.pending(used, clock(12, 31)) is None
assert schedule.pending(used, clock(12, 30, day=10)) == (daily, clock(12, day=10))
# Two due at once arrive in time order, whichever order the file holds them in.
both = schedule.Document([bed, daily])
assert schedule.pending(both, clock(23, 45)) == (bed, clock(23, 30, day=9))
# A ledger nobody can read silences nothing: the day is said again rather than lost.
broken = schedule.Document([daily], {"daily": "yesterday-ish"})
assert schedule.pending(broken, clock(12, 30)) == (daily, clock(12))

# A one-off is spent once it is said: it leaves the file with its ledger entry, since
# there is nothing left to keep. A repeating one keeps both.
spent = schedule.mark_said(schedule.Document([once]), once, clock(12))
assert spent.schedules == [] and spent.said == {}
kept = schedule.mark_said(schedule.Document([daily], {"gone": "2026-11-08T12:00"}), daily, clock(12))
assert [entry.id for entry in kept.schedules] == ["daily"]
assert kept.said == {"daily": "2026-11-09T12:00"}  # and the id that left is gone

# A schedule nobody named is named after its first words, counted up if that is taken.
assert schedule.free_id(schedule.Document(), "It is lunchtime and the user works") == (
    "it-is-lunchtime-and"
)
named = schedule.Document([schedule.make("it-is-lunchtime-and", "12:00", "m")])
assert schedule.free_id(named, "It is lunchtime and the user works") == (
    "it-is-lunchtime-and-2"
)
assert schedule.free_id(schedule.Document(), "!!!") == "nudge"

# Adding refuses an id that is taken; removing an unknown one says what there is.
added = schedule.add(schedule.Document(), daily)
assert [entry.id for entry in added.schedules] == ["daily"]
try:
    schedule.add(added, schedule.make("daily", "13:00", "m"))
except ValueError as error:
    assert "already a schedule called daily" in str(error), error
else:
    raise AssertionError("a duplicate id was accepted")
removed, was = schedule.remove(schedule.Document([daily, bed], {"daily": "x", "bed": "y"}), "daily")
assert was.id == "daily" and [entry.id for entry in removed.schedules] == ["bed"]
assert removed.said == {"bed": "y"}
try:
    schedule.remove(removed, "nope")
except ValueError as error:
    assert "no schedule called nope" in str(error) and "bed" in str(error), error
else:
    raise AssertionError("removing an unknown id was accepted")


# The file: a missing one is empty, one that is not ours is an error rather than
# something to write over, and a write leaves no half file behind.
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "nudge.json"
    assert schedule.load(path) == schedule.Document()
    schedule.save(path, schedule.Document([daily], {"daily": "2026-11-09T12:00"}))
    assert schedule.load(path) == schedule.Document(
        [daily], {"daily": "2026-11-09T12:00"}
    )
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "schedules": [
            {
                "id": "daily",
                "at": "12:00",
                "within": 120,
                "repeat": "daily",
                "message": "m",
            }
        ],
        "said": {"daily": "2026-11-09T12:00"},
    }
    assert not (Path(folder) / "nudge.json.new").exists()
    # A key nobody knows is dropped, and what the file does say is read.
    path.write_text(
        json.dumps(
            {
                "version": 1,
                "schedules": [{"id": "lunch", "at": "12:00", "message": "m"}],
            }
        ),
        encoding="utf-8",
    )
    reloaded = schedule.load(path)
    assert [(entry.id, entry.at, entry.within, entry.repeat) for entry in reloaded.schedules] == [
        ("lunch", "12:00", schedule.DEFAULT_WITHIN, "daily")
    ]
    assert reloaded.said == {}
    for broken in (
        "{not json",
        "[]",
        '{"schedules": {}}',
        '{"schedules": [1]}',
        '{"schedules": [{"id": "a", "message": "m"}]}',
        '{"schedules": [{"id": "a", "at": "noon", "message": "m"}]}',
        '{"schedules": [{"id": "a", "at": "12:00", "message": "m"},'
        ' {"id": "a", "at": "13:00", "message": "m"}]}',
        '{"schedules": [], "said": {"a": 1}}',
    ):
        path.write_text(broken, encoding="utf-8")
        try:
            schedule.load(path)
        except ValueError as error:
            assert str(path) in str(error), error
        else:
            raise AssertionError(f"{broken!r} was accepted")

# The listing names every schedule, its time and how often; an empty file says so.
assert schedule.describe(schedule.Document()) == "No schedules."
listing = schedule.describe(schedule.Document([bed, daily]))
assert listing.startswith("Schedules:\n- daily at 12:00, daily"), listing
assert "- bed at 23:30, daily, within 60 min: Go to bed." in listing
assert listing.index("daily") < listing.index("bed")  # in time order, whatever the file says


# Her tools write that file and answer with what is in it now, so the model never has
# to guess what it changed. This needs zrb, which everything above does without.
import zrb_nudge.zrb_side as nudge  # noqa: E402
from zrb_nudge import settings, trigger  # noqa: E402

with tempfile.TemporaryDirectory() as folder:
    saved_file, saved_prompt = settings.FILE, settings.PROMPT
    settings.FILE = Path(folder) / "nudge.json"
    try:
        answer = nudge.AddSchedule("12:00", "It is lunchtime and the user is still working.")
        assert answer.startswith("Added it-is-lunchtime-and.\n\nSchedules:\n- "), answer
        assert "at 12:00, daily, within 120 min" in answer
        listed = schedule.load(settings.FILE)
        assert [(entry.id, entry.repeat) for entry in listed.schedules] == [
            ("it-is-lunchtime-and", "daily")
        ]
        # A name makes it addressable, and a second call with the same name is refused
        # without touching the file.
        assert "Added lunch." in nudge.AddSchedule(
            "22:30", "It is late and the user is still working.", id="lunch", repeat="weekdays"
        )
        refused = nudge.AddSchedule("23:00", "x", id="lunch")
        assert refused.startswith("Not added: there is already a schedule called lunch"), refused
        assert len(schedule.load(settings.FILE).schedules) == 2
        # A time it cannot read is refused by name, and nothing is written.
        assert nudge.AddSchedule("noon", "x", id="noon").startswith("Not added: at must read like")
        assert len(schedule.load(settings.FILE).schedules) == 2
        assert nudge.RemoveSchedule("  lunch  ") == (
            "Removed lunch (22:30, weekdays).\n\nSchedules:\n- "
            "it-is-lunchtime-and at 12:00, daily, within 120 min:"
            " It is lunchtime and the user is still working."
        )
        assert nudge.RemoveSchedule("lunch").startswith("Not removed: there is no schedule called lunch")
        # A file that is not ours is reported, not overwritten: it may hold somebody's work.
        settings.FILE.write_text("{oops", encoding="utf-8")
        assert nudge.AddSchedule("12:00", "x").startswith("Not added: ")
        assert nudge.RemoveSchedule("x").startswith("Not removed: ")
        assert settings.FILE.read_text(encoding="utf-8") == "{oops"
    finally:
        settings.FILE, settings.PROMPT = saved_file, saved_prompt

# What a due moment turns into: the reminder, then what to do with it. A prompt set to
# nothing leaves the reminder alone, with no trailing space to trip over.
with tempfile.TemporaryDirectory() as folder:
    saved_file = settings.FILE
    settings.FILE = Path(folder) / "nudge.json"
    try:
        settings.PROMPT = "Say this in your own words."
        text = trigger.make_nudge_input(daily, clock(12)).text
        assert text == (
            "[SYSTEM NUDGE 12:00, not typed by the user] m Say this in your own words."
        ), text
        # {nothing_to_say} is the one placeholder it reads: a white label can name its own
        # silence, and the default one is the ellipsis zrb-avatar shows and does not speak.
        settings.PROMPT = "Nobody there? {nothing_to_say}. Else say it."
        assert trigger.make_nudge_input(daily, clock(12)).text.endswith(
            "Nobody there? …. Else say it."
        )
        # The shipped instruction asks for the one thing a reminder cannot know by itself:
        # whether the moment still applies. It names no other package to ask.
        if not os.environ.get(f"{schedule.prefix()}_NUDGE_PROMPT"):
            assert "nothing to say" in saved_prompt, saved_prompt
            assert "{nothing_to_say}" in saved_prompt, saved_prompt
            assert "Avatar" not in saved_prompt and "desk" not in saved_prompt, saved_prompt
        settings.PROMPT = "   "
        assert trigger.make_nudge_input(daily, clock(12)).text == (
            "[SYSTEM NUDGE 12:00, not typed by the user] m"
        )
        assert trigger.make_nudge_input(daily, clock(12)).source.modality == "text"
    finally:
        settings.FILE, settings.PROMPT = saved_file, saved_prompt


async def _a_due_moment_is_offered():
    """The trigger, end to end: one look, one turn, and the moment written down first."""
    with tempfile.TemporaryDirectory() as folder:
        saved = (settings.FILE, settings.SECONDS, settings.NUDGE, trigger.get_now)
        settings.FILE = Path(folder) / "nudge.json"
        settings.SECONDS, settings.NUDGE = 0.001, "auto"
        trigger.get_now = lambda: clock(12, 30)
        try:
            settings.PROMPT = "Say this in your own words."
            schedule.save(settings.FILE, schedule.Document([daily, bed]))
            generator = nudge.nudge_watch()
            try:
                turn = await asyncio.wait_for(anext(generator), timeout=10)
            finally:
                await generator.aclose()
            # Written before the turn: an error, a restart or a second zrb cannot repeat it.
            assert schedule.load(settings.FILE).said == {"daily": "2026-11-09T12:00"}
            assert schedule.pending(schedule.load(settings.FILE), clock(12, 31)) is None
            # Off is off: the same file, the same moment, no turn at all.
            settings.NUDGE = "off"
            silent = nudge.nudge_watch()
            try:
                await asyncio.wait_for(anext(silent), timeout=1)
            except StopAsyncIteration:
                pass
            else:
                raise AssertionError("a trigger switched off still offered a turn")
            finally:
                await silent.aclose()
            return turn
        finally:
            settings.FILE, settings.SECONDS, settings.NUDGE, trigger.get_now = saved
            settings.PROMPT = saved_prompt


turn = asyncio.run(_a_due_moment_is_offered())
assert turn.text == (
    "[SYSTEM NUDGE 12:00, not typed by the user] m Say this in your own words."
), turn.text
# The trigger is registered whatever the switch says, the way the zrb's sources are:
# the switch is read when it runs, not when zrb starts.
from zrb.builtin import llm_chat as chat  # noqa: E402

assert nudge.nudge_watch in chat.triggers

# The same three commands are zrb tasks, reached as `zrb nudge <command>`, and their
# action returns the words the command line prints rather than printing them itself.
from zrb import cli as zrb_cli  # noqa: E402

for command in ("show", "install", "uninstall"):
    reached, _, _ = zrb_cli.extract_node(["nudge", command])
    assert reached.name == command, reached


# The command line: `init-path` is gone, and the one job that writes appends the
# module line once, says what it wrote, and takes it away again -- with the marker,
# and with the old path line it replaces.
PREFIX = schedule.prefix()
INIT_MODULES = f"{PREFIX}_INIT_MODULES"
MODULE_LINE = f'export {INIT_MODULES}="${{{INIT_MODULES}:+${INIT_MODULES},}}zrb_nudge"'
# The old line as another install wrote it: the path belongs to a site-packages this
# checkout never sees, which is why it is recognised by its tail rather than by name.
OLD_VAR = f"{PREFIX}_INIT_SCRIPTS"
OLD_PATH = "/x/site-packages/zrb_nudge/zrb_init.py"
OLD_LINE = f'export {OLD_VAR}="${{{OLD_VAR}:{OLD_PATH}"'
# And the module name the release before this one wrote in its place: zrb cannot import
# it any more, so it is a line to find and take away, not one to leave in a profile.
OLD_MODULE_LINE = (
    f'export {INIT_MODULES}="${{{INIT_MODULES}:+${INIT_MODULES},}}zrb_nudge.zrb_init"'
)
assert cli.export_line() == MODULE_LINE, cli.export_line()


def ran(*arguments):
    """What the command line did: its stdout, its stderr, and the status it raised."""
    out, err = io.StringIO(), io.StringIO()
    saved, argv = sys.argv, ["zrb-nudge", *arguments]
    sys.argv = argv
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                cli.main()
            except SystemExit as stop:
                return out.getvalue(), err.getvalue(), stop.code
    finally:
        sys.argv = saved
    return out.getvalue(), err.getvalue(), None


# `init-path` writes nothing a shell line could capture, warns where the user will see
# it, and exits 2 the way zrb-board refuses an argument it does not know.
out, err, status = ran("init-path")
assert status == 2 and out == "", (status, out)
assert err == (
    "zrb-nudge: `init-path` is gone. Load this package as an init module instead:\n"
    f"  {MODULE_LINE}\n"
), err

with tempfile.TemporaryDirectory() as folder:
    own = "# the user's own lines\nalias ll='ls -l'\n"
    profile = Path(folder) / "shellrc"
    profile.write_text(own, encoding="utf-8")
    # install appends the marker and the module line, and says what it wrote.
    out, err, status = ran("install", str(profile))
    assert (status, err) == (None, ""), (status, err)
    assert profile.read_text(encoding="utf-8") == f"{own}{cli.MARKER}\n{MODULE_LINE}\n"
    assert MODULE_LINE in out, out
    # Running it again is not a second line.
    out, err, status = ran("install", str(profile))
    assert profile.read_text(encoding="utf-8").count(MODULE_LINE) == 1
    assert "already loads" in out, out
    # A profile whose last line has no newline does not get that line glued to ours.
    bare = Path(folder) / "bare"
    bare.write_text("export EDITOR=vi", encoding="utf-8")
    ran("install", str(bare))
    assert bare.read_text(encoding="utf-8") == f"export EDITOR=vi\n{cli.MARKER}\n{MODULE_LINE}\n"
    # A profile that still loads the file by path is refused and left as it was: both
    # lines together would load the package twice.
    stale = Path(folder) / "stale"
    stale.write_text(f"{OLD_LINE}\n", encoding="utf-8")
    out, err, status = ran("install", str(stale))
    assert out == "", out
    assert (status, err.strip()) == (
        1,
        f"{stale} still loads zrb-nudge by path. Run `zrb-nudge uninstall` first.",
    ), (status, out, err)
    assert stale.read_text(encoding="utf-8") == f"{OLD_LINE}\n"
    # uninstall takes the marker, the old path line and the module line with it.
    mixed = Path(folder) / "mixed"
    mixed.write_text(
        f"alias ll='ls -l'\n{OLD_LINE}\n{cli.MARKER}\n{MODULE_LINE}\n", encoding="utf-8"
    )
    out, err, status = ran("uninstall", str(mixed))
    assert (status, err) == (None, ""), (status, err)
    assert mixed.read_text(encoding="utf-8") == "alias ll='ls -l'\n"
    # A line that only mentions either form in a comment is not a line that loads it.
    commented = Path(folder) / "commented"
    commented.write_text(f"# {OLD_PATH}\n# zrb_nudge\n", encoding="utf-8")
    ran("install", str(commented))
    assert commented.read_text(encoding="utf-8").endswith(f"{cli.MARKER}\n{MODULE_LINE}\n")
    out, err, status = ran("uninstall", str(commented))
    assert commented.read_text(encoding="utf-8") == f"# {OLD_PATH}\n# zrb_nudge\n"
    # A line that loads this package beside other modules is the user's list, not one
    # to drop whole: uninstall leaves it and names the entry to take out.
    shared = Path(folder) / "shared"
    combined = 'export ZRB_INIT_MODULES="company.tasks,zrb_nudge"\n'
    shared.write_text(combined, encoding="utf-8")
    out, err, status = ran("install", str(shared))
    assert "already loads" in out, out
    assert shared.read_text(encoding="utf-8") == combined
    out, err, status = ran("uninstall", str(shared))
    assert shared.read_text(encoding="utf-8") == combined
    assert status == 1, status  # it still loads, and says so rather than pretending
    assert "Take zrb_nudge out of that line" in err, err
    # An old path line shared with another package keeps that package's path: deleting the
    # line whole would stop the other one loading too, so only our entry goes.
    together = Path(folder) / "together"
    their_path = "/opt/company/tasks.py"
    shared_old = f'export {OLD_VAR}="${{{OLD_VAR}:{their_path}:{OLD_PATH}"\n'
    together.write_text(shared_old, encoding="utf-8")
    out, err, status = ran("uninstall", str(together))
    assert (status, err) == (None, ""), (status, err)
    assert together.read_text(encoding="utf-8") == (
        f'export {OLD_VAR}="${{{OLD_VAR}:{their_path}"\n'
    ), together.read_text(encoding="utf-8")
    assert their_path in out, out
    # The form a real install wrote: `$VAR:` then the paths, no braces.
    proper = Path(folder) / "proper"
    proper_line = "export " + OLD_VAR + '="$' + OLD_VAR + ":" + their_path + ":" + OLD_PATH + '"\n'
    proper.write_text(proper_line, encoding="utf-8")
    ran("uninstall", str(proper))
    assert proper.read_text(encoding="utf-8") == (
        "export " + OLD_VAR + '="$' + OLD_VAR + ":" + their_path + '"\n'
    ), proper.read_text(encoding="utf-8")
    # ... and with only this package's path after it, the line is nothing but itself.
    alone_old = Path(folder) / "alone-old"
    alone_old.write_text(
        "export " + OLD_VAR + '="$' + OLD_VAR + ":" + OLD_PATH + '"\n', encoding="utf-8"
    )
    ran("uninstall", str(alone_old))
    assert alone_old.read_text(encoding="utf-8") == "\n", repr(alone_old.read_text(encoding="utf-8"))
    # When this package's path is all the line holds, the line goes whole.
    only = Path(folder) / "only"
    only.write_text(f"{OLD_LINE}\n", encoding="utf-8")
    ran("uninstall", str(only))
    assert only.read_text(encoding="utf-8") == "\n", repr(only.read_text(encoding="utf-8"))
    # A line carrying a comment it cannot read past is left alone and named, not rewritten.
    trailing = Path(folder) / "trailing"
    with_comment = f'{OLD_LINE}  # the old install\n'
    trailing.write_text(with_comment, encoding="utf-8")
    out, err, status = ran("uninstall", str(trailing))
    assert trailing.read_text(encoding="utf-8") == with_comment
    assert status == 1, status
    assert "by hand" in err, err
    # A hand-written line that loads only this package is ours: uninstall takes it away
    # whole, whether or not it is spelled the way install spells it.
    alone = Path(folder) / "alone"
    handwritten = 'export ZRB_INIT_MODULES="zrb_nudge"\n'
    alone.write_text(handwritten, encoding="utf-8")
    out, err, status = ran("install", str(alone))
    assert "already loads" in out, out
    assert alone.read_text(encoding="utf-8") == handwritten
    out, err, status = ran("uninstall", str(alone))
    assert (status, err) == (None, ""), (status, err)
    assert alone.read_text(encoding="utf-8") == "\n", repr(alone.read_text(encoding="utf-8"))
    # A module whose name merely starts with ours is somebody else's.
    dotted = Path(folder) / "dotted"
    theirs_too = 'export ZRB_INIT_MODULES="zrb_nudge_extra"\n'
    dotted.write_text(theirs_too, encoding="utf-8")
    ran("install", str(dotted))
    assert dotted.read_text(encoding="utf-8") == f"{theirs_too}{cli.MARKER}\n{MODULE_LINE}\n"
    # Lines that only mention either form are somebody else's: no reason to refuse, and
    # no line to delete.
    theirs = (
        'export MY_INIT_MODULES="company.zrb_nudge_helpers"\n'
        f'echo "Debug path: {OLD_PATH}"\n'
        'printf \'%s\\n\' "$ZRB_INIT_MODULES includes zrb_nudge"\n'
    )
    other = Path(folder) / "other"
    other.write_text(theirs, encoding="utf-8")
    out, err, status = ran("install", str(other))
    assert (status, err) == (None, ""), (status, err)
    assert other.read_text(encoding="utf-8").endswith(f"{MODULE_LINE}\n")
    ran("uninstall", str(other))
    assert other.read_text(encoding="utf-8") == theirs
    # Another white-labeled zrb's list is not this run's to touch.
    elsewhere = Path(folder) / "elsewhere"
    other_prefix = "ACME_INIT_MODULES" if PREFIX != "ACME" else "ZRB_INIT_MODULES"
    foreign = f'export {other_prefix}="zrb_nudge"\n'
    elsewhere.write_text(foreign, encoding="utf-8")
    out, err, status = ran("uninstall", str(elsewhere))
    assert elsewhere.read_text(encoding="utf-8") == foreign
    assert "Removed" not in out, out
    # Nor is another prefix's old path line: install adds this prefix's line beside it
    # rather than refusing, and uninstall does not rewrite what is not its own.
    foreign_old = Path(folder) / "foreign-old"
    other_scripts = other_prefix.replace("_INIT_MODULES", "_INIT_SCRIPTS")
    foreign_line = f'export {other_scripts}="${{{other_scripts}:{OLD_PATH}"\n'
    foreign_old.write_text(foreign_line, encoding="utf-8")
    out, err, status = ran("install", str(foreign_old))
    assert (status, err) == (None, ""), (status, err)
    assert foreign_old.read_text(encoding="utf-8") == f"{foreign_line}{cli.MARKER}\n{MODULE_LINE}\n"
    ran("uninstall", str(foreign_old))
    assert foreign_old.read_text(encoding="utf-8") == foreign_line
    # Uninstalling what is not there, and what is not ours, says so rather than failing.
    ran("uninstall", Path(folder) / "missing")
    out, err, status = ran("uninstall", commented)
    assert (status, err) == (None, "") and "nothing changed" in out, (status, out, err)
    # The profile that went in comes out as it was.
    ran("uninstall", profile)
    assert profile.read_text(encoding="utf-8") == own
    # A profile the release before this one wrote names the module this package used to
    # be. zrb cannot import that name, so install refuses beside it rather than adding a
    # second entry, and uninstall finds that line and takes it away.
    older = Path(folder) / "older"
    older.write_text(f"alias ll='ls -l'\n{OLD_MODULE_LINE}\n", encoding="utf-8")
    out, err, status = ran("install", str(older))
    assert out == "", out
    assert status == 1, status
    assert "zrb_nudge.zrb_init" in err and "uninstall" in err, err
    assert older.read_text(encoding="utf-8") == f"alias ll='ls -l'\n{OLD_MODULE_LINE}\n"
    out, err, status = ran("uninstall", str(older))
    assert (status, err) == (None, ""), (status, err)
    assert older.read_text(encoding="utf-8") == "alias ll='ls -l'\n"
    # Beside another module it is the user's list, so it stays and the entry is named --
    # the old name, because that is the one the line holds.
    older_shared = 'export ZRB_INIT_MODULES="company.tasks,zrb_nudge.zrb_init"\n'
    shared_old_module = Path(folder) / "shared-old-module"
    shared_old_module.write_text(older_shared, encoding="utf-8")
    out, err, status = ran("uninstall", str(shared_old_module))
    assert (status, out) == (1, ""), (status, out)
    assert "Take zrb_nudge.zrb_init out of that line" in err, err
    assert shared_old_module.read_text(encoding="utf-8") == older_shared

print("ok")
