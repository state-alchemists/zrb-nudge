"""zrb-nudge's zrb side: the two file tools and the trigger that reads the file.

    export ZRB_INIT_MODULES="${ZRB_INIT_MODULES:+$ZRB_INIT_MODULES,}zrb_nudge.zrb_init"

Loading this registers AddSchedule, RemoveSchedule and the trigger. Settings live in
zrb_nudge/settings.py; the README is the user-facing reference.
"""

import os

from zrb import CFG
from zrb.builtin import llm_chat

os.environ.setdefault("_ZRB_ENV_PREFIX", CFG.ENV_PREFIX)

from zrb_nudge.compat import auto_approve  # noqa: E402
from zrb_nudge.tools import AddSchedule, RemoveSchedule  # noqa: E402
from zrb_nudge.trigger import nudge_watch  # noqa: E402


def register_nudge_units() -> None:
    """Give the chat the two tools and the trigger.

    Neither tool needs approval: both write a file the trigger re-reads, so a wrong
    reminder is undone by the next call.
    """
    for tool in (AddSchedule, RemoveSchedule):
        llm_chat.append_tool(tool)
        llm_chat.prepend_tool_policy(auto_approve(tool.__name__, kwargs_patterns=None))
    llm_chat.append_trigger(nudge_watch)


register_nudge_units()
