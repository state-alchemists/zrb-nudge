"""zrb-nudge's zrb side: the two file tools, the trigger that reads the file,
and the three commands as tasks.

    export ZRB_INIT_MODULES="${ZRB_INIT_MODULES:+$ZRB_INIT_MODULES,}zrb_nudge.zrb_init"

Loading this registers AddSchedule, RemoveSchedule, the trigger and `zrb nudge`.
Settings live in zrb_nudge/settings.py; the README is the user-facing reference.
"""

import os

from zrb.plugin import CFG, auto_approve, on_chat, require_plugin_api

require_plugin_api(1, 0, plugin="zrb-nudge")

os.environ.setdefault("_ZRB_ENV_PREFIX", CFG.ENV_PREFIX)

from zrb_nudge.tasks import register_nudge_tasks  # noqa: E402
from zrb_nudge.tools import AddSchedule, RemoveSchedule  # noqa: E402
from zrb_nudge.trigger import nudge_watch  # noqa: E402


def register_nudge_units(task) -> None:
    """Give the chat the two tools and the trigger.

    Neither tool needs approval: both write a file the trigger re-reads, so a wrong
    reminder is undone by the next call. The callback runs when the chat task loads,
    so `zrb --help` does not pay for the model stack this plugin rides on.
    """
    for tool in (AddSchedule, RemoveSchedule):
        task.append_tool(tool)
        task.prepend_tool_policy(auto_approve(tool.__name__))
    task.append_trigger(nudge_watch)


on_chat(register_nudge_units)
register_nudge_tasks()
