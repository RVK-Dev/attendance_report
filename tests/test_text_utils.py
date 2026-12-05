"""tests/test_text_utils.py - ניקוי טקסט מ-OCR."""
from attendance_report.parsing.text_utils import DECIMAL, strip_direction_marks


def test_direction_marks_are_removed():
    assert strip_direction_marks("\u200fשלום\u200e 6.50") == "שלום 6.50"


def test_text_without_marks_is_unchanged():
    assert strip_direction_marks("abc 1.00") == "abc 1.00"


def test_decimal_finds_all_decimals_in_a_row():
    assert DECIMAL.findall("08:00 15:00 00:30 6.50 6.50 0.00") == ["6.50", "6.50", "0.00"]
