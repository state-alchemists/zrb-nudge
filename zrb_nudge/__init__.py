"""zrb-nudge: scheduled reminders for zrb, written by the agent into a file you can read.

zrb loads this package by name -- `ZRB_INIT_MODULES=zrb_nudge` -- so the package is the
entry point and there is no separate init module. `zrb_side.py` holds what loading it
registers; it is imported only when zrb with its plugin facade is there, because the
console command and the schedule file work on their own.
"""

try:
    import zrb.plugin  # noqa: F401
except ModuleNotFoundError:
    # No zrb, or a zrb older than the facade: the console command still runs.
    pass
else:
    from zrb_nudge import zrb_side  # noqa: F401
