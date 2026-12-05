"""tests/test_type_b_transformer.py - שינוי דו"ח סוג B, והבחירה של הטרנספורמציה לפי סוג."""
from dataclasses import replace
from datetime import time
from pathlib import Path

import pytest

from attendance_report.domain.invariants import check_report
from attendance_report.domain.models import ReportType
from attendance_report.parsing.type_a_parser import TypeAParser
from attendance_report.parsing.type_b_parser import TypeBParser
from attendance_report.transformation.base import TransformStrategy, Transformer
from attendance_report.transformation.transformer import (
    NO_CHANGES, TransformRules, get_transformer, transform,
)
from attendance_report.transformation.type_a_strategy import TypeAStrategy
from attendance_report.transformation.type_b_strategy import TypeBStrategy

FIXTURES = Path(__file__).parent / "fixtures"
FILES = ["b5_cells_noisy.txt", "b10_cells_noisy.txt"]

ONLY_LENGTH = TransformRules(
    remove_shabbat=False, max_shift_minutes=0, length_change_probability=1.0, length_deltas=(30,)
)


def load(filename):
    return TypeBParser().parse((FIXTURES / filename).read_text(encoding="utf-8"))


# ---------- הבחירה לפי סוג ----------

def test_factory_picks_the_matching_strategy():
    type_a, type_b = get_transformer(ReportType.TYPE_A), get_transformer(ReportType.TYPE_B)
    assert isinstance(type_a, Transformer) and isinstance(type_a.strategy, TypeAStrategy)
    assert isinstance(type_b, Transformer) and isinstance(type_b.strategy, TypeBStrategy)


def test_strategy_interface_cannot_be_used_directly():
    with pytest.raises(TypeError):
        TransformStrategy()


def test_transform_works_for_both_types_without_the_caller_knowing_the_type():
    type_a = TypeAParser().parse("2 גליליון יום ראשון 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00")
    type_b = load("b5_cells_noisy.txt")
    assert transform(type_a, rules=NO_CHANGES).report_type is ReportType.TYPE_A
    assert transform(type_b, rules=NO_CHANGES).report_type is ReportType.TYPE_B


# ---------- דו"ח B ----------

@pytest.mark.parametrize("filename", FILES)
def test_no_changes_gives_an_equal_report_that_is_a_new_object(filename):
    report = load(filename)
    result = transform(report, rules=NO_CHANGES)
    assert result == report
    assert result is not report
    assert all(new is not old for new, old in zip(result.rows, report.rows))


@pytest.mark.parametrize("filename", FILES)
def test_same_seed_gives_identical_output(filename):
    report = load(filename)
    assert transform(report, seed=4) == transform(report, seed=4)


@pytest.mark.parametrize("filename", FILES)
def test_different_seeds_give_different_outputs(filename):
    report = load(filename)
    assert len({transform(report, seed=seed) for seed in range(5)}) > 1


@pytest.mark.parametrize("filename", FILES)
def test_original_is_not_changed(filename):
    report = load(filename)
    transform(report, seed=3)
    assert report == load(filename)


@pytest.mark.parametrize("filename", FILES)
@pytest.mark.parametrize("seed", range(15))
def test_invariants_hold_after_transform(filename, seed):
    assert check_report(transform(load(filename), seed=seed)) == []


def test_length_change_recomputes_the_row_and_the_summary():
    report = load("b5_cells_noisy.txt")
    result = transform(report, rules=ONLY_LENGTH)
    worked = [row for row in result.rows if row.total_hours is not None]
    assert all(row.exit == time(12, 30) and row.total_hours == 4.0 for row in worked)
    assert result.summary.total_hours == round(84.0 + 24 * 0.5, 2)       # 96.0
    assert result.summary.total_pay == round(2574.60 + 12 * 30.65, 2)    # 2942.4
    assert result.summary.work_days == 20                                 # אותו מספר ימים


def test_row_that_would_leave_the_day_is_not_changed():
    row = load("b5_cells_noisy.txt").rows[0]
    late = replace(row, exit=time(23, 50), total_hours=15.33)
    assert TypeBStrategy().change_length(late, 30) == late


def test_shabbat_with_hours_is_emptied_and_summary_follows():
    report = load("b5_cells_noisy.txt")
    saturday = replace(report.rows[2], entry=time(8, 30), exit=time(12, 0), total_hours=3.5)
    assert saturday.weekday == "שבת"
    with_work = replace(report, rows=(report.rows[0], report.rows[1], saturday) + report.rows[3:])
    original_summary = replace(
        with_work.summary, total_hours=87.5, work_days=21, total_pay=round(87.5 * 30.65, 2)
    )
    with_work = replace(with_work, summary=original_summary)

    rules = TransformRules(remove_shabbat=True, max_shift_minutes=0, length_change_probability=0.0)
    result = transform(with_work, rules=rules)

    assert result.rows[2].total_hours is None and result.rows[2].entry is None
    assert result.summary.work_days == 20
    assert result.summary.total_hours == 84.0
