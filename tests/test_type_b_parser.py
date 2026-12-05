"""tests/test_type_b_parser.py - פרסור דו"ח סוג B.

הקבצים ב-tests/fixtures הם פלט ה-OCR האמיתי (עם הרעש שלו): הנטוי בתאריכים נקרא
כספרה, ובתאים האפורים של שבת וחג יש תווים אקראיים.
"""
from datetime import date, time
from pathlib import Path

import pytest

from attendance_report.domain.invariants import check_report
from attendance_report.domain.models import ReportType
from attendance_report.errors import ParseError
from attendance_report.parsing.type_b_parser import (
    TypeBParser, _distance, _find_start_date, _resolve, _looks_like_work_day,
)

FIXTURES = Path(__file__).parent / "fixtures"


def parse(filename):
    return TypeBParser().parse((FIXTURES / filename).read_text(encoding="utf-8"))


def worked(report):
    return [row for row in report.rows if row.total_hours is not None]


# ---------- n_r_5_n (ספטמבר 2022) ----------

def test_b5_dates_are_rebuilt_from_the_sequence():
    report = parse("b5_cells_noisy.txt")
    assert report.report_type is ReportType.TYPE_B
    assert len(report.rows) == 31
    assert report.rows[0].date == date(2022, 9, 1)
    assert report.rows[-1].date == date(2022, 10, 1)
    assert report.rows[0].weekday == "חמישי"          # 1/9/22 היה יום חמישי


def test_b5_noise_in_grey_cells_is_not_a_work_day():
    report = parse("b5_cells_noisy.txt")
    assert len(worked(report)) == 24
    assert report.rows[2].total_hours is None          # 3/9 שבת, עם רעש בתאים
    assert report.rows[9].entry is None                # 10/9 שבת


def test_b5_all_work_days_are_8_30_to_12_00():
    for row in worked(parse("b5_cells_noisy.txt")):
        assert (row.entry, row.exit, row.total_hours) == (time(8, 30), time(12, 0), 3.5)


def test_b5_broken_entry_is_repaired_from_exit_and_total():
    report = parse("b5_cells_noisy.txt")
    assert report.rows[29].entry == time(8, 30)         # נקרא 8:36


def test_b5_summary():
    summary = parse("b5_cells_noisy.txt").summary
    assert (summary.work_days, summary.total_hours) == (20, 84.0)
    assert (summary.hourly_rate, summary.total_pay) == (30.65, 2574.6)


def test_b5_passes_the_invariants():
    assert check_report(parse("b5_cells_noisy.txt")) == []


# ---------- n_r_10_n (ינואר 2023) ----------

def test_b10_dates_are_rebuilt_from_the_sequence():
    report = parse("b10_cells_noisy.txt")
    assert report.rows[0].date == date(2023, 1, 1)
    assert report.rows[-1].date == date(2023, 1, 31)
    assert report.rows[0].weekday == "ראשון"


def test_b10_has_21_work_days():
    assert len(worked(parse("b10_cells_noisy.txt"))) == 21


def test_b10_digit_confusions_are_repaired():
    rows = parse("b10_cells_noisy.txt").rows
    assert rows[24].entry == time(8, 6)                  # נקרא 3:06
    assert rows[25].entry == time(8, 2)                  # נקרא 3:02


def test_b10_row_with_two_broken_fields_is_repaired():
    last = parse("b10_cells_noisy.txt").rows[30]          # נקרא: 3:00 | 110 | 3.17
    assert (last.entry, last.exit, last.total_hours) == (time(8, 0), time(11, 10), 3.17)


def test_b10_summary_and_invariants():
    report = parse("b10_cells_noisy.txt")
    assert report.summary.total_pay == 2038.59
    assert check_report(report) == []


# ---------- פונקציות קטנות ----------

def test_confusable_digits_are_cheaper_than_other_substitutions():
    assert _distance("8:36", "8:30") < _distance("8:34", "8:30")


def test_resolve_fixes_a_broken_entry():
    assert _resolve(("3:06", "11:03", "2.95"), prior=None) == (8 * 60 + 6, 11 * 60 + 3, 2.95)


def test_resolve_fills_a_missing_total():
    assert _resolve(("8:30", "12:00", ""), prior=None) == (8 * 60 + 30, 12 * 60, 3.5)


def test_resolve_restores_a_lost_dot():
    assert _resolve(("8:01", "11:05", "307"), prior=None) == (8 * 60 + 1, 11 * 60 + 5, 3.07)


@pytest.mark.parametrize("tokens", [("", "5", "13333"), ("", ":", ":"), ("", "", ""), ("8:30", "", "")])
def test_noise_is_not_a_work_day(tokens):
    assert not _looks_like_work_day(tokens)


def test_start_date_is_none_when_nothing_matches():
    assert _find_start_date(["abc", "", "xyz", ""]) is None


def test_empty_text_is_a_parse_error():
    with pytest.raises(ParseError):
        TypeBParser().parse("")


def test_summary_falls_back_to_the_rows_when_missing():
    text = "row: 1/9/22 | 8:30 | 12:00 | 3.50\nrow: 2/9/22 | 8:30 | 12:00 | 3.50\nrow: 3/9/22 | 8:30 | 12:00 | 3.50\n"
    summary = TypeBParser().parse(text).summary
    assert (summary.work_days, summary.total_hours) == (3, 10.5)
