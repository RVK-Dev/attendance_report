"""tests/test_invariants.py - בדיקות לכללי ההגיון של דו"ח."""
from dataclasses import replace
from datetime import date, time

from attendance_report.domain.invariants import check_report, check_row
from attendance_report.parsing.type_a_parser import TypeAParser

LINES = [
    "2 גליליון יום ראשון 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00",
    "2 גליליון יום שני 08:00 16:00 00:30 7.50 7.50 0.00 0.00 0.00",
    "2 גליליון יום שלישי 08:00 15:00 00:30 6.50 0.00 0.00 6.50 0.00",
]


def make_report():
    return TypeAParser().parse("\n".join(LINES))


def test_valid_report_has_no_violations():
    assert check_report(make_report()) == []


def test_exit_before_entry_is_reported():
    row = replace(make_report().rows[0], entry=time(16, 0), exit=time(8, 0))
    assert any("אחרי" in problem for problem in check_row(row))


def test_wrong_total_is_reported():
    row = replace(make_report().rows[0], total_hours=9.0)
    assert any("סה\"כ" in problem for problem in check_row(row))


def test_columns_that_do_not_add_up_are_reported():
    row = replace(make_report().rows[0], hours_100=1.0)
    assert any("עמודות" in problem for problem in check_row(row))


def test_summary_that_does_not_match_rows_is_reported():
    report = make_report()
    broken = replace(report, summary=replace(report.summary, total_hours=999.0))
    problems = check_report(broken)
    assert any("סיכום" in problem for problem in problems)


def test_row_number_is_included_in_the_message():
    report = make_report()
    bad_row = replace(report.rows[1], total_hours=1.0)
    broken = replace(report, rows=(report.rows[0], bad_row, report.rows[2]))
    assert any(problem.startswith("שורה 2") for problem in check_report(broken))


# ---------- כללי תאריך ----------
def test_weekday_that_does_not_match_the_date_is_reported():
    row = replace(make_report().rows[0], date=date(2022, 10, 2), weekday="שני")   # 2/10/2022 הוא ראשון
    assert any("אינו מתאים" in problem for problem in check_row(row))


def test_shabbat_hours_on_a_non_saturday_are_reported():
    row = replace(make_report().rows[0], date=date(2022, 10, 2), hours_shabbat=6.5, hours_100=0.0)
    assert any("שאינו שבת" in problem for problem in check_row(row))


def test_dates_that_do_not_increase_are_reported():
    report = make_report()
    first = replace(report.rows[0], date=date(2022, 10, 9))
    second = replace(report.rows[1], date=date(2022, 10, 2))
    broken = replace(report, rows=(first, second, report.rows[2]))
    assert any("אינם עולים" in problem for problem in check_report(broken))


# ---------- סיכום של סוג B ----------
def make_type_b_report():
    from pathlib import Path
    from attendance_report.parsing.type_b_parser import TypeBParser
    text = (Path(__file__).parent / "fixtures" / "b5_cells_noisy.txt").read_text(encoding="utf-8")
    return TypeBParser().parse(text)


def test_type_b_total_hours_that_do_not_match_the_rows_are_reported():
    report = make_type_b_report()
    broken = replace(report, summary=replace(report.summary, total_hours=90.0))
    assert any("סה\"כ שעות" in problem for problem in check_report(broken))


def test_type_b_pay_that_is_not_hours_times_rate_is_reported():
    report = make_type_b_report()
    broken = replace(report, summary=replace(report.summary, total_pay=3000.0))
    assert any("שעות כפול מחיר" in problem for problem in check_report(broken))


def test_a_valid_type_b_report_has_no_violations():
    assert check_report(make_type_b_report()) == []
