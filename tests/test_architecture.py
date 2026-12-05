"""tests/test_architecture.py - כללי מבנה שמוודאים שהקוד נשאר מסודר.

הבדיקות קוראות את קבצי המקור, ונכשלות אם מישהו מחזיר בטעות את התלות במנוע ה-OCR
לכמה מקומות, או מוסיף if על סוג הדו"ח מחוץ למילונים (registries).
"""
import re
from pathlib import Path

import attendance_report

PACKAGE = Path(attendance_report.__file__).parent
SOURCES = sorted(PACKAGE.rglob("*.py"))


def files_matching(pattern: str) -> list[str]:
    regex = re.compile(pattern, re.MULTILINE)
    return [
        path.relative_to(PACKAGE).as_posix()
        for path in SOURCES
        if regex.search(path.read_text(encoding="utf-8"))
    ]


def test_only_the_ocr_module_imports_the_ocr_engine():
    assert files_matching(r"^\s*(import|from)\s+pytesseract\b") == ["parsing/ocr.py"]


def test_only_the_ocr_module_imports_the_pdf_library():
    assert files_matching(r"^\s*(import|from)\s+(fitz|pymupdf)\b") == ["parsing/ocr.py"]


def test_nothing_branches_on_the_report_type():
    # הבחירה לפי סוג נעשית רק בעזרת מילונים: PARSERS, INPUT_READERS, STRATEGIES, LAYOUTS, SUMMARY_CHECKS
    assert files_matching(r"report_type\s*(is|==|!=)") == []


def test_direction_marks_are_only_defined_in_text_utils():
    assert files_matching(r"u200[ef]") == ["parsing/text_utils.py"]


def test_minutes_of_day_conversion_is_defined_once():
    assert files_matching(r"^def (_?minutes_of_day|_minutes|time_from_minutes|_format_minutes|format_minutes)\b") == ["domain/timeutil.py"]


def test_transform_rules_numbers_live_in_config():
    assert files_matching(r"^class TransformRules\b") == ["config.py"]
    assert files_matching(r"^(CLASSIFIER_MIN_LINES|LOCATION_MIN_ROWS|LOCATION_MIN_SIMILARITY|HOURS_TOLERANCE|OCR_DPI)\s*=") == ["config.py"]


def test_there_is_no_empty_except():
    assert files_matching(r"except[^\n]*:\s*\n\s*pass\b") == []
    assert files_matching(r"except\s*:") == []


def test_the_runner_does_not_create_its_parts():
    text = (PACKAGE / "runner.py").read_text(encoding="utf-8")
    assert "HtmlRenderer" not in text
    assert "import transform" not in text and "get_transformer" not in text
    assert "read_report" not in text
