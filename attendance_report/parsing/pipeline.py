"""parsing/pipeline.py - מ-PDF ל-AttendanceReport: OCR, זיהוי סוג ופרסור.

לכל סוג יש דרך קריאה משלו (ב-INPUT_READERS), ואחריה הפרסר המתאים:
    A: OCR בעברית על כל העמוד, ותאריכים נקראים בנפרד באנגלית.
    B: קריאה תא-תא לפי קווי הטבלה.
"""
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path

from attendance_report.domain.models import AttendanceReport, ReportType
from attendance_report.parsing.classifier import classify_report
from attendance_report.parsing.date_ocr import ocr_dates
from attendance_report.parsing.ocr import ocr_pdf
from attendance_report.parsing.parsers import get_parser
from attendance_report.parsing.table_cells import ocr_pdf_cells

InputReader = Callable[[Path, str], tuple[str, Sequence[date] | None]]


def _read_type_a(pdf_path: Path, first_pass_text: str):
    return first_pass_text, ocr_dates(pdf_path)  # הטקסט כבר נקרא לצורך הזיהוי


def _read_type_b(pdf_path: Path, first_pass_text: str):
    return ocr_pdf_cells(pdf_path), None


INPUT_READERS: dict[ReportType, InputReader] = {
    ReportType.TYPE_A: _read_type_a,
    ReportType.TYPE_B: _read_type_b,
}


def read_report(pdf_path: str | Path) -> AttendanceReport:
    pdf_path = Path(pdf_path)
    first_pass_text = ocr_pdf(pdf_path)
    report_type = classify_report(first_pass_text)
    raw_text, dates = INPUT_READERS[report_type](pdf_path, first_pass_text)
    return get_parser(report_type).parse(raw_text, dates=dates)

