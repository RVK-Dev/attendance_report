"""tests/test_calendar_he.py - שמות ימים בעברית לפי תאריך."""
from datetime import date

from attendance_report.domain.calendar_he import hebrew_weekday


def test_known_dates_from_the_real_report():
    assert hebrew_weekday(date(2022, 10, 2)) == "ראשון"
    assert hebrew_weekday(date(2022, 10, 3)) == "שני"
    assert hebrew_weekday(date(2022, 10, 7)) == "שישי"
    assert hebrew_weekday(date(2022, 10, 8)) == "שבת"


def test_every_day_of_a_week_has_a_different_name():
    names = {hebrew_weekday(date(2022, 10, day)) for day in range(2, 9)}
    assert len(names) == 7


def test_period_label_matches_the_card_title_in_the_reports():
    from attendance_report.domain.calendar_he import period_label
    assert period_label(date(2022, 9, 1)) == "ספט-22"
    assert period_label(date(2023, 1, 15)) == "ינו-23"
