"""tests/test_transformer.py - בדיקות לכללי השינוי ולטרנספורמציה (שלב 5)."""
from dataclasses import replace
from datetime import time
from pathlib import Path

import pytest

from attendance_report.domain.invariants import check_report
from attendance_report.parsing.type_a_parser import TypeAParser
from attendance_report.transformation.rules import change_length, remove_shabbat, shift_row
from attendance_report.transformation.transformer import NO_CHANGES, TransformRules, transform

FIXTURES = Path(__file__).parent / "fixtures"

# סדר: מקום, יום, כניסה, יציאה, הפסקה, סה"כ, 100%, 125%, 150%, שבת
LINES = [
    "2 גליליון יום ראשון 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00",
    "2 גליליון יום שני 08:00 16:00 00:30 7.50 7.50 0.00 0.00 0.00",
    "2 גליליון יום שלישי 08:00 15:00 00:30 6.50 0.00 0.00 6.50 0.00",   # כולו 150%
    "2 גליליון שבת 09:00 16:00 00:30 6.50 0.00 0.00 0.00 6.50",         # שבת
    "2 גליליון יום רביעי 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00",
]

ONLY_SHABBAT = TransformRules(
    remove_shabbat=True, max_shift_minutes=0, length_change_probability=0.0
)


def make_report():
    return TypeAParser().parse("\n".join(LINES))


# ---------- כל כלל לבד ----------

def test_remove_shabbat_removes_only_shabbat_rows():
    rows = list(make_report().rows)
    result = remove_shabbat(rows)
    assert len(result) == 4
    assert all((row.hours_shabbat or 0) == 0 for row in result)


def test_shift_row_moves_both_times_and_keeps_total():
    row = make_report().rows[0]
    shifted = shift_row(row, 20)
    assert shifted.entry == time(8, 20)
    assert shifted.exit == time(15, 20)
    assert shifted.total_hours == row.total_hours


def test_shift_row_does_nothing_if_it_leaves_the_day():
    row = make_report().rows[0]
    assert shift_row(row, 24 * 60) == row


def test_change_length_recomputes_total_and_keeps_hours_in_same_column():
    row = make_report().rows[0]            # 08:00-15:00, הפסקה 30, כולו 100%
    longer = change_length(row, 30)
    assert longer.exit == time(15, 30)
    assert longer.total_hours == 7.0
    assert longer.hours_100 == 7.0
    assert longer.hours_150 == 0.0


def test_change_length_keeps_150_percent_row_in_150_column():
    row = make_report().rows[2]
    longer = change_length(row, 30)
    assert longer.hours_150 == 7.0
    assert longer.hours_100 == 0.0


def test_change_length_leaves_row_alone_if_hours_are_split_between_columns():
    row = replace(make_report().rows[0], hours_100=3.0, hours_150=3.5)
    assert change_length(row, 30) == row


# ---------- הטרנספורמציה כולה ----------

def test_no_changes_returns_equal_but_separate_objects():
    report = make_report()
    result = transform(report, rules=NO_CHANGES)
    assert result == report
    assert result is not report
    assert all(new is not old for new, old in zip(result.rows, report.rows))


def test_without_shabbat_summary_is_recomputed():
    result = transform(make_report(), rules=ONLY_SHABBAT)
    assert len(result.rows) == 4
    assert result.summary.work_days == 4
    assert result.summary.total_shabbat == 0.0
    assert result.summary.total_hours == 27.0      # 6.5 + 7.5 + 6.5 + 6.5


def test_same_seed_gives_identical_output():
    report = make_report()
    assert transform(report, seed=7) == transform(report, seed=7)


def test_different_seeds_give_different_outputs():
    report = make_report()
    assert len({transform(report, seed=seed) for seed in range(5)}) > 1


def test_original_report_is_not_changed():
    report = make_report()
    transform(report, seed=3)
    assert report == make_report()


@pytest.mark.parametrize("seed", range(25))
def test_invariants_hold_after_transform(seed):
    assert check_report(transform(make_report(), seed=seed)) == []


def test_default_rules_remove_shabbat():
    result = transform(make_report(), seed=1)
    assert all((row.hours_shabbat or 0) == 0 for row in result.rows)


# ---------- על הקבצים האמיתיים ----------

@pytest.mark.parametrize("filename", ["a_r_9_raw.txt", "a_r_25_raw.txt"])
def test_real_file_source_report_is_valid(filename):
    report = TypeAParser().parse((FIXTURES / filename).read_text(encoding="utf-8"))
    assert check_report(report) == []


@pytest.mark.parametrize("filename", ["a_r_9_raw.txt", "a_r_25_raw.txt"])
@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_real_file_invariants_hold_after_transform(filename, seed):
    report = TypeAParser().parse((FIXTURES / filename).read_text(encoding="utf-8"))
    assert check_report(transform(report, seed=seed)) == []


def test_real_file_a_r_9_without_shabbat():
    report = TypeAParser().parse((FIXTURES / "a_r_9_raw.txt").read_text(encoding="utf-8"))
    result = transform(report, rules=ONLY_SHABBAT)
    assert result.summary.work_days == 19          # 22 פחות שלוש שבתות
    assert result.summary.total_hours == 123.5     # 143 פחות 19.5
    assert result.summary.total_shabbat == 0.0
