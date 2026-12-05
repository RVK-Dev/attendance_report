"""domain/timeutil.py - עבודה עם שעות ביום. המקום היחיד שממיר בין time, דקות ומחרוזת."""
import re
from datetime import time

DAY_MINUTES = 24 * 60

_CLOCK = re.compile(r"(\d{1,2}):(\d{2})")


def minutes_of_day(value: time) -> int:
    return value.hour * 60 + value.minute


def time_from_minutes(minutes: int) -> time:
    return time(minutes // 60, minutes % 60)


def format_minutes(minutes: int) -> str:
    """510 -> '8:30'"""
    return f"{minutes // 60}:{minutes % 60:02d}"


def parse_clock(text: str) -> int | None:
    """'8:30' או '08:30' -> 510. None אם זו לא שעה חוקית (למשל '25:99' או '8-30')."""
    match = _CLOCK.fullmatch(text)
    if match is None:
        return None
    hours, minutes = int(match[1]), int(match[2])
    if hours >= 24 or minutes >= 60:
        return None
    return hours * 60 + minutes
