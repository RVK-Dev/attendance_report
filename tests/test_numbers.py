"""tests/test_numbers.py - ניקוי מספרים מ-OCR."""
import pytest

from attendance_report.domain.numbers import clean_number


@pytest.mark.parametrize(
    "text, expected",
    [
        ("2,.574.60", "2574.60"),     # בדיוק מה שה-OCR החזיר
        ("2,574.60", "2574.60"),
        ("84.00", "84.00"),
        ("20", "20"),
        ("", ""),
    ],
)
def test_clean_number(text, expected):
    assert clean_number(text) == expected
