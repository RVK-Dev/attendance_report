"""tests/test_writers_and_config.py - כותבי פלט והגדרות."""
from dataclasses import FrozenInstanceError

import pytest

from attendance_report.config import NO_CHANGES, TransformRules
from attendance_report.generation.writers import WRITERS, write_html


def test_available_formats():
    assert set(WRITERS) == {"html", "pdf"}


def test_html_writer_writes_the_file_and_creates_the_folder(tmp_path):
    result = write_html("<p>שלום</p>", tmp_path / "new_folder" / "report_v0")
    assert result.name == "report_v0.html"
    assert result.read_text(encoding="utf-8") == "<p>שלום</p>"


def test_html_writer_keeps_dots_in_the_name(tmp_path):
    assert write_html("x", tmp_path / "scan.2022_v1").name == "scan.2022_v1.html"


def test_default_rules_and_no_changes():
    rules = TransformRules()
    assert (rules.max_shift_minutes, rules.shift_step_minutes) == (30, 5)
    assert rules.remove_shabbat is True
    assert NO_CHANGES.remove_shabbat is False and NO_CHANGES.max_shift_minutes == 0


def test_rules_are_frozen():
    with pytest.raises(FrozenInstanceError):
        TransformRules().max_shift_minutes = 99
