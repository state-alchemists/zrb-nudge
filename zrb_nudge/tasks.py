"""The three commands as zrb tasks, under `zrb nudge`.

A task returns the string its command returns, and zrb's runner prints the result
of a task, so the words live in one place and both entries say them. A command
that refuses raises, which fails the task with the same sentence.
"""

from pathlib import Path

from zrb import AnyContext, Group, StrInput, Task, cli

from zrb_nudge.commands import INIT_MODULE, install, profile_path, show, uninstall

GROUP_NAME = "nudge"


def register_nudge_tasks() -> Group:
    """Put `show`, `install` and `uninstall` on the zrb command line."""
    group = cli.add_group(
        Group(
            GROUP_NAME,
            description="Scheduled reminders, and the line that loads them into zrb.",
        )
    )
    group.add_task(
        Task(
            name="show",
            description="The schedule file, the schedules in it, and what has been said.",
            action=show_task,
        )
    )
    group.add_task(
        Task(
            name="install",
            description=f"Append `{INIT_MODULE}` to a shell profile, once.",
            input=_profile_input(),
            action=install_task,
        )
    )
    group.add_task(
        Task(
            name="uninstall",
            description="Take that line and its marker out of a shell profile again.",
            input=_profile_input(),
            action=uninstall_task,
        )
    )
    return group


def show_task(_: AnyContext) -> str:
    """The schedule file, the schedules in it, and what has been said."""
    return show()


def install_task(ctx: AnyContext) -> str:
    """Append the init-module line to a shell profile, once."""
    return install(_chosen_profile(ctx))


def uninstall_task(ctx: AnyContext) -> str:
    """Take the init-module line and its marker out of a shell profile."""
    return uninstall(_chosen_profile(ctx))


def _profile_input() -> StrInput:
    """The profile to write; empty means the one this shell reads."""
    return StrInput(
        "profile",
        description="The profile to write; the one this shell reads when left empty.",
        default="",
        # Both are needed for the empty default to mean "this shell's profile": zrb prompts
        # whenever `always_prompt` is left at its True default, and rejects the empty answer
        # `allow_empty=False` forbids -- so `zrb nudge install` would ask, then refuse.
        allow_empty=True,
        always_prompt=False,
    )


def _chosen_profile(ctx: AnyContext) -> Path:
    return Path(ctx.input.profile).expanduser() if ctx.input.profile else profile_path()
