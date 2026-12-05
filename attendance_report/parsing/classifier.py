"""parsing/classifier.py - שלב 3: זיהוי סוג הדו"ח.

כניסה: מחרוזת גולמית מה-OCR.  יציאה: ReportType.
הפונקציה לא מכירה קבצים ולא PDF - רק טקסט.

כל סוג מגדיר פונקציית ניקוד משלו (כמה "ראיות" יש בטקסט שזה הסוג שלו), והמילון
SCORERS ממפה סוג לפונקציה. הסוג עם הניקוד הגבוה ביותר מנצח, ובתיקו זורקים שגיאה
במקום לנחש. כדי להוסיף סוג חדש כותבים פונקציית ניקוד ומוסיפים שורה למילון.
"""
from collections.abc import Callable

from attendance_report.config import CLASSIFIER_MIN_LINES
from attendance_report.domain.models import ReportType
from attendance_report.errors import ClassificationError
from attendance_report.parsing.text_utils import DECIMAL, strip_direction_marks


def _score_type_a(text: str) -> int:
    lines = text.splitlines()
    score = 0

    # סימן מילים: כותרת החברה. ה-OCR עלול לשבש, לכן מחפשים רק "הנשר"
    if "הנשר" in text:
        score += 1

    # סימן מבני: שורות ארוכות - 4 מספרים עשרוניים ומעלה
    long_lines = [line for line in lines if len(DECIMAL.findall(line)) >= 4]
    if len(long_lines) >= CLASSIFIER_MIN_LINES:
        score += 1
    return score


def _score_type_b(text: str) -> int:
    lines = text.splitlines()
    score = 0

    # סימן מבני: קווי הטבלה נקראים כתו |
    pipe_lines = [line for line in lines if "|" in line]
    if len(pipe_lines) >= CLASSIFIER_MIN_LINES:
        score += 1

    # סימן מבני: שורות קצרות - מספר עשרוני אחד בלבד
    short_lines = [line for line in lines if len(DECIMAL.findall(line)) == 1]
    if len(short_lines) >= CLASSIFIER_MIN_LINES:
        score += 1
    return score


SCORERS: dict[ReportType, Callable[[str], int]] = {
    ReportType.TYPE_A: _score_type_a,
    ReportType.TYPE_B: _score_type_b,
}


def classify_report(raw_text: str) -> ReportType:
    text = strip_direction_marks(raw_text)
    scores = {report_type: scorer(text) for report_type, scorer in SCORERS.items()}

    best = max(scores.values())
    winners = [report_type for report_type, score in scores.items() if score == best]
    if len(winners) != 1:
        details = ", ".join(f"{report_type.value}={score}" for report_type, score in scores.items())
        raise ClassificationError(f"לא ניתן לזהות את סוג הדו\"ח ({details})")
    return winners[0]
