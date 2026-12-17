"""The settings zrb-nudge reads when zrb loads it.

The prefix follows zrb's own (`CFG.ENV_PREFIX`, `ZRB` by default), so a
white-labeled zrb reads its own names.
"""

import os

from zrb_nudge import config

NOTHING_TO_SAY = "…"
DEFAULT_PROMPT = (
    "Say this to the user in your own words, briefly. If there is nothing to say -- the"
    " reminder no longer applies, the conversation shows it already happened, or it would"
    " tell the user something they already know -- reply exactly {nothing_to_say}, so"
    " nothing is said. A lunch reminder for someone who has eaten is nothing to say; a"
    " bedtime reminder for someone still awake is worth saying."
)

NUDGE = os.getenv(f"{config.prefix()}_NUDGE", "auto").strip().lower()  # auto | off
FILE = config.nudge_file()
SECONDS = float(config.setting("SECONDS", "60"))
PROMPT = config.setting("PROMPT", DEFAULT_PROMPT)
