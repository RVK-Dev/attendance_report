"""tests/test_date_ocr.py - קריאת התאריכים מה-PDF האמיתי.

הבדיקות מדלגות אם הקובץ לא נמצא ב-input_pdfs/.
"""
from datetime import date
from pathlib import Path

import pytest

from attendance_report.parsing.date_ocr import ocr_dates

INPUT = Path(__file__).parent.parent / "input_pdfs"


@pytest.mark.skipif(not (INPUT / "a_r_9.pdf").exists(), reason="input_pdfs/a_r_9.pdf לא נמצא")
def test_a_r_9_dates():
    dates = ocr_dates(INPUT / "a_r_9.pdf")
    assert len(dates) == 22
    assert dates[0] == date(2022, 10, 2)
    assert dates[-1] == date(2022, 10, 31)
    assert dates == sorted(dates)


@pytest.mark.skipif(not (INPUT / "a_r_25.pdf").exists(), reason="input_pdfs/a_r_25.pdf לא נמצא")
def test_a_r_25_dates():
    dates = ocr_dates(INPUT / "a_r_25.pdf")
    assert len(dates) == 15
    assert dates[0] == date(2023, 2, 1)
    assert dates[-1] == date(2023, 2, 27)
    assert dates == sorted(dates)
