"""tests/test_timeutil.py - המרות שעה."""
from datetime import time

import pytest

from attendance_report.domain.timeutil import format_minutes, minutes_of_day, parse_clock, time_from_minutes


def test_time_and_minutes_round_trip():
    assert minutes_of_day(time(8, 30)) == 510
    assert time_from_minutes(510) == time(8, 30)


def test_format_minutes_has_no_leading_zero_on_the_hour():
    assert format_minutes(510) == "8:30"
    assert format_minutes(11 * 60 + 5) == "11:05"


@pytest.mark.parametrize("text, expected", [("8:30", 510), ("08:30", 510), ("11:05", 665), ("0:00", 0)])
def test_parse_clock_valid(text, expected):
    assert parse_clock(text) == expected


@pytest.mark.parametrize("text", ["25:99", "24:00", "8:60", "830", "8-30", "", "abc", "8:3"])
def test_parse_clock_invalid_is_none(text):
    assert parse_clock(text) is None
