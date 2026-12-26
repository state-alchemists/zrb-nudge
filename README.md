# zrb-nudge

Scheduled reminders for [zrb](https://github.com/state-alchemists/zrb). A reminder is a
line in a JSON file; two tools write that file, and a trigger reads it and offers the
agent a turn when a reminder's moment comes. Nothing here needs a window or a face: it
works in any `zrb chat`.

## Install

```sh
pipx inject --include-apps zrb zrb-nudge   # if zrb came from pipx
# pip install zrb-nudge                    # if zrb came from pip, in that same venv
zrb-nudge install                          # once: writes the module line zrb reads on every start
zrb chat
```

zrb imports that module when it starts, so the package has to be importable by the
zrb process itself — installed in the environment zrb runs from, not in a venv of
its own. `pipx inject --include-apps zrb zrb-nudge` puts it there beside zrb and links
the `zrb-nudge` command the next line calls; without `--include-apps` the package
arrives and the command does not, so `zrb-nudge install` is not found. `pipx install
zrb-nudge` on its own reaches neither zrb nor this, and zrb would say it cannot
import `zrb_nudge`. (Before this version zrb ran the file by path, which
worked from a separate environment.) The zrb side needs zrb 4.21.0 or newer, the first
release with `zrb.plugin`; the `zrb` extra declares that floor (`pip install -e ".[zrb]"`
in a checkout, `pipx inject zrb zrb-nudge` beside a newer zrb).

The first `install` has to be the console script: until the profile loads the module, zrb has
no `nudge` group to run. It appends these two lines to the profile your shell reads (`~/.zshrc`
for zsh, `~/.bashrc` for bash, else `~/.profile`) and prints what it wrote:

```sh
# zrb-nudge: the nudge trigger and its tools, in every zrb chat
export ZRB_INIT_MODULES="${ZRB_INIT_MODULES:+$ZRB_INIT_MODULES,}zrb_nudge"
```

Open a new shell afterwards; from then on the commands are zrb's own tasks — `zrb nudge
install`, `zrb nudge uninstall`, `zrb nudge show`. `uninstall` takes those lines out again and
leaves the rest of the file alone. The variable follows zrb's prefix (`ZRB` by
default), so a white-labeled zrb gets its own name.

zrb loads this package by module name now, not by the path of its `zrb_side.py`:
the name has no path separator in it, and zrb imports the module instead of
running a file and adding a directory to `sys.path`. `zrb-nudge init-path` is gone
— it prints nothing and exits 2 with the line to write instead.

Coming from a version that wrote `ZRB_INIT_SCRIPTS`: take that line out before
`install` writes the new one. `uninstall` removes either form, and `install` refuses to
write while the old line is still there, because the two together would load the package
twice. A version between the two wrote `ZRB_INIT_MODULES=…zrb_nudge.zrb_init`, a module
this release no longer has: `uninstall` removes that line too, and `install` refuses
beside it rather than write a second entry that would sit with a broken one.

## Using it

Ask the agent, in a normal turn:

> remind me at 15:30 that the deploy starts at 16:00

> stop reminding me to stretch

It answers with `AddSchedule` or `RemoveSchedule`. You can also write the file
yourself — the tools read exactly what they wrote:

```sh
zrb nudge show     # the file, the schedules in it, and when each last spoke
```

## The file

`~/.zrb/nudge.json`, or wherever `ZRB_NUDGE_FILE` points:

```json
{
  "schedules": [
    {
      "id": "lunch",
      "at": "12:00",
      "within": 120,
      "repeat": "daily",
      "message": "It is lunchtime and the user is still working."
    }
  ],
  "said": {"lunch": "2026-11-09T12:00"}
}
```

| Key | What it means |
| --- | --- |
| `id` | The name `RemoveSchedule` takes. Leave it off in a tool call and it is made from the first words of the message. |
| `at` | A time of day on the 24-hour clock, `12:30`. `24:00` is the end of the day. |
| `within` | Minutes after `at` during which the moment is still true, so a zrb started at 13:10 can still mention the 12:00 lunch. Past that, the moment is gone and the next one is tomorrow. |
| `repeat` | `daily`, `weekdays` (Monday to Friday) or `once`. A `once` reminder removes itself after it has been said, since it has nothing left to say. |
| `message` | The situation, not the words: the turn says it in the agent's own voice. |
| `said` | When each moment was last used. Written by the trigger, not by you. |

A window that runs past midnight is a window: `23:30` with `within: 60` is still due
at `00:15`, and it is still 23:30's reminder. Only these keys are kept; anything else
you add is dropped on the next write.

## Settings

The prefix follows zrb's own (`CFG.ENV_PREFIX`, `ZRB` by default), so a white-labeled
zrb reads its own names.

| Setting | Default | Read by | What it does |
| --- | --- | --- | --- |
| `ZRB_NUDGE` | `auto` | zrb side | `auto` offers a turn when a moment is due and unsaid; `off` never does. |
| `ZRB_NUDGE_FILE` | `~/.zrb/nudge.json` | zrb side + CLI | The schedule file. |
| `ZRB_NUDGE_SECONDS` | `60` | zrb side | Seconds between looking at the file. Reading it costs nothing, so a due moment arrives within a minute. |
| `ZRB_NUDGE_PROMPT` | the reminder check below | zrb side | What the turn asks for, after the reminder itself. `{nothing_to_say}` is the one placeholder it reads (`…`); an empty value asks for nothing, so the reminder is the whole turn. |
| `ZRB_NUDGE_PROFILE` | empty | `install` | The profile to write, instead of the one this shell reads. |

The shipped `ZRB_NUDGE_PROMPT` is, wrapped here for reading:

```text
Say this to the user in your own words, briefly. If there is nothing to say -- the reminder
no longer applies, the conversation shows it already happened, or it would tell the user
something they already know -- reply exactly {nothing_to_say}, so nothing is said. A lunch
reminder for someone who has eaten is nothing to say; a bedtime reminder for someone still
awake is worth saying.
```

## What a nudge turn is

A due moment becomes a user turn that says so, wrapped here for reading. The opening
`[SYSTEM …]` is the marker zrb reads as "written by the system, not by the user", so the agent
does not mistake the reminder for something the user typed:

```
[SYSTEM NUDGE 12:00, not typed by the user] It is lunchtime and the user is still working.
Say this to the user in your own words, briefly. If there is nothing to say -- the reminder
no longer applies, the conversation shows it already happened, or it would tell the user
something they already know -- reply exactly …, so nothing is said. A lunch reminder for
someone who has eaten is nothing to say; a bedtime reminder for someone still awake is worth
saying.
```

- It is a normal turn: the model answers it with its tools, its memory and its rules.
- **Whether the reminder still applies is the agent's judgment, not this package's.** A lunch
  reminder is worth saying to someone who has not eaten; a bedtime reminder to someone still
  awake. This package knows the moment arrived, not what the conversation already settled, so
  the prompt asks the agent to read that and answer `…` when there is nothing to say.
- A turn that starts while another is running is **queued behind it**, not dropped.
- One moment per look, earliest first: three reminders due at once arrive as three
  turns a minute apart, not one wall of text.
- The moment is written to `said` **before** the turn starts, so a turn that errors, a
  restart, or two zrb processes on the same file cannot say the same thing twice.

## Independence

Nothing here imports another package or reads another package's files. What it shares is a
convention: `…` means "nothing to say", and a reply of `…` renders as silence rather than as
a sentence. Everything else is the agent's, decided from the conversation it is already in.

## The command line

The three commands are tasks on zrb's own command line. Each returns the words its command
prints, so zrb prints them; they come with the plugin, so they exist wherever
`zrb_nudge` is loaded.

```sh
zrb nudge show
zrb nudge install [--profile ~/.zshrc]
zrb nudge uninstall [--profile ~/.zshrc]
```

| Task | What it does |
| --- | --- |
| `zrb nudge install` | Appends the module line and its marker to the profile, once, and says what it wrote. Refuses while the profile still loads the package by path. |
| `zrb nudge uninstall` | Removes the marker, the old path line and the module line, and nothing else. A line that loads this package beside other modules is left as it is, and named, because dropping it would take the others with it. |
| `zrb nudge show` | The schedule file, the schedules in it, and when each last spoke. |

`install` is the one the console script still owns on a first run, because the group cannot
exist before the profile loads the module. The `zrb-nudge` console script keeps the same
three, takes the profile as a positional argument, and prints what the task returns, so it
works on a machine with no zrb at all:

```sh
zrb-nudge install [profile]
zrb-nudge uninstall [profile]
zrb-nudge show
```

`zrb-nudge init-path` is gone: it writes the warning to stderr and exits 2, so write the
module line instead.

## Develop

```sh
pip install -e ".[zrb]"
python test_nudge.py    # the file, the tools, the trigger and the command line
python test_ci.py       # the CI configuration is what keeps a secret out of a pull request
```

| File | Role |
| --- | --- |
| `zrb_nudge/config.py` | The settings prefix and the schedule file's path. |
| `zrb_nudge/settings.py` | The settings read when zrb loads the package: the switch, the file, the interval, and the prompt. |
| `zrb_nudge/schedule/` | The file itself: schedules, windows, the ledger of what has been said, which moment is due, and the edits that add or remove one. No zrb, no clock of its own. |
| `zrb_nudge/tools.py` | `AddSchedule` and `RemoveSchedule`, the two tools that write the file. |
| `zrb_nudge/trigger.py` | The trigger that reads the file and offers a turn. |
| `zrb_nudge/zrb_side.py` | The zrb side, imported when the package is loaded through `ZRB_INIT_MODULES`: it registers the tools, the trigger and the tasks. |
| `zrb_nudge/tasks.py` | The `nudge` group on zrb's command line: one task per command, each returning what its command returns. |
| `zrb_nudge/commands.py` | The `zrb-nudge` commands, `install`, `uninstall` and `show`: what each one does, and the sentence a refusal carries. |
| `zrb_nudge/__main__.py` | The `zrb-nudge` console script: the argument parse, the printing, and the exit codes. |
| `test_nudge.py` | The checklist above, as assertions. |
