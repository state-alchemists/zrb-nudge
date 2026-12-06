"""The settings zrb-nudge reads when zrb loads it.

The prefix follows zrb's own (`CFG.ENV_PREFIX`, `ZRB` by default), so a
white-labeled zrb reads its own names.
"""

import os

from zrb_nudge import config

NOTHING_TO_SAY = "…"
DEFAULT_PROMPT = (
    "Before saying anything, check whether the user is at the desk -- AvatarStatus answers it"
    " where zrb-avatar is loaded -- and if nobody is there reply exactly {nothing_to_say}, so"
    " nothing is said. Otherwise say this to the user in your own words, briefly."
)

NUDGE = os.getenv(f"{config.prefix()}_NUDGE", "auto").strip().lower()  # auto | off
FILE = config.nudge_file()
SECONDS = float(config.setting("SECONDS", "60"))
PROMPT = config.setting("PROMPT", DEFAULT_PROMPT)
