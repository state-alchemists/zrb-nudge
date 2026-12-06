"""Reading and formatting a time of day."""

MINUTES_PER_HOUR = 60


def parse_time_of_day(text: str) -> int:
    """Minutes into the day for a time like "12:30"; 24:00 is the end of the day."""
    hour_text, _, minute_text = str(text).strip().partition(":")
    try:
        hour, minute = int(hour_text), int(minute_text)
    except ValueError:
        raise ValueError(_format_error(text)) from None
    if (
        not 0 <= hour <= 24
        or not 0 <= minute < MINUTES_PER_HOUR
        or (hour == 24 and minute)
    ):
        raise ValueError(_format_error(text))
    return hour * MINUTES_PER_HOUR + minute


def format_time_of_day(minutes: int) -> str:
    """A time like "09:05" from minutes into the day."""
    return f"{minutes // MINUTES_PER_HOUR:02d}:{minutes % MINUTES_PER_HOUR:02d}"


def _format_error(text: object) -> str:
    return f"at must read like 12:30 on the 24-hour clock; got {text!r}"
