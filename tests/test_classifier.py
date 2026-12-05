"""tests/test_classifier.py - בדיקות לשלב 3 (זיהוי סוג הדו"ח).

הבדיקות רצות על טקסטים שכבר עברו OCR (קבצי _raw.txt), ולכן הן מהירות
ולא תלויות ב-Tesseract.
"""
from pathlib import Path

import pytest

from attendance_report.domain.models import ReportType
from attendance_report.errors import ClassificationError
from attendance_report.parsing import classifier
from attendance_report.parsing.classifier import classify_report

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "filename, expected",
    [
        ("a_r_9_raw.txt", ReportType.TYPE_A),
        ("a_r_25_raw.txt", ReportType.TYPE_A),
        ("n_r_5_n_raw.txt", ReportType.TYPE_B),
        ("n_r_10_n_raw.txt", ReportType.TYPE_B),
    ],
)
def test_sample_files_are_classified_correctly(filename, expected):
    assert classify_report(load(filename)) == expected


def test_empty_text_raises_error():
    with pytest.raises(ValueError):
        classify_report("")


def test_unrelated_text_raises_error():
    with pytest.raises(ValueError):
        classify_report("זה סתם טקסט שאין בו שום דו\"ח נוכחות")


def test_the_error_is_a_classification_error_with_the_scores():
    with pytest.raises(ClassificationError) as caught:
        classify_report("")
    assert "TYPE_A=0" in str(caught.value) and "TYPE_B=0" in str(caught.value)


# ---------- הבחירה לפי מילון ----------

def with_scorers(scorers, action):
    original = classifier.SCORERS
    classifier.SCORERS = scorers
    try:
        return action()
    finally:
        classifier.SCORERS = original


def test_the_type_with_the_highest_score_wins():
    scorers = {ReportType.TYPE_A: lambda text: 1, ReportType.TYPE_B: lambda text: 5}
    assert with_scorers(scorers, lambda: classify_report("x")) == ReportType.TYPE_B


def test_a_tie_raises_even_when_the_score_is_high():
    scorers = {ReportType.TYPE_A: lambda text: 3, ReportType.TYPE_B: lambda text: 3}
    with pytest.raises(ClassificationError):
        with_scorers(scorers, lambda: classify_report("x"))


def test_the_scorers_receive_text_without_direction_marks():
    seen = []
    scorers = {ReportType.TYPE_A: lambda text: seen.append(text) or 1}
    with_scorers(scorers, lambda: classify_report("a\u200fb\u200e"))
    assert seen == ["ab"]
