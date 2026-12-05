"""domain/invariants.py - הכללים שחייבים להתקיים בכל דו"ח הגיוני (סוגים A ו-B).

check_report מחזירה רשימת הפרות (ריקה = הדו"ח תקין). משתמשים בה בשני מקומות:
  1. על הדו"ח שנקרא מה-PDF: הפרה שם אומרת ששגיאת OCR לא נתפסה.
  2. על הדו"ח אחרי השינוי: הפרה שם אומרת שכלל שינוי שבר את הדו"ח.
"""
from collections.abc import Callable

from attendance_report.config import HOURS_TOLERANCE
from attendance_report.domain.calendar_he import SATURDAY_PYTHON_WEEKDAY, hebrew_weekday
from attendance_report.domain.models import AttendanceReport, AttendanceRow, ReportType
from attendance_report.domain.summary import build_summary
from attendance_report.domain.timeutil import minutes_of_day



def check_row(row: AttendanceRow) -> list[str]:
    problems = []

    if row.entry is not None and row.exit is not None:
        if minutes_of_day(row.exit) <= minutes_of_day(row.entry):
            problems.append("שעת היציאה אינה אחרי שעת הכניסה")
        elif row.total_hours is not None:
            # בסוג B אין הפסקה: סה"כ = יציאה פחות כניסה
            break_minutes = 0 if row.break_duration is None else int(row.break_duration.total_seconds() // 60)
            expected = (minutes_of_day(row.exit) - minutes_of_day(row.entry) - break_minutes) / 60
            if abs(expected - row.total_hours) > HOURS_TOLERANCE:
                problems.append(
                    f"סה\"כ {row.total_hours} שונה מיציאה פחות כניסה פחות הפסקה ({expected:.2f})"
                )

    if row.date is not None:
        if row.weekday is not None and row.weekday != hebrew_weekday(row.date):
            problems.append(f"היום {row.weekday} אינו מתאים לתאריך {row.date:%d/%m/%Y}")
        if (row.hours_shabbat or 0) > 0 and row.date.weekday() != SATURDAY_PYTHON_WEEKDAY:
            problems.append("יש שעות שבת בתאריך שאינו שבת")

    columns = (row.hours_100, row.hours_125, row.hours_150, row.hours_shabbat)
    if row.total_hours is not None and all(value is not None for value in columns):
        if abs(sum(columns) - row.total_hours) > HOURS_TOLERANCE:
            problems.append("עמודות 100%/125%/150%/שבת אינן מסתכמות לסה\"כ של השורה")

    return problems


def _check_type_b_summary(report: AttendanceReport) -> list[str]:
    problems = []
    summary = report.summary
    rows_hours = sum(row.total_hours or 0 for row in report.rows)
    if abs(rows_hours - summary.total_hours) > 0.05:
        problems.append(f"סיכום: סה\"כ שעות הוא {summary.total_hours} ובשורות {rows_hours:.2f}")
    if summary.hourly_rate is not None and summary.total_pay is not None:
        expected_pay = summary.total_hours * summary.hourly_rate
        if abs(expected_pay - summary.total_pay) > 0.5:
            problems.append(f"סיכום: שעות כפול מחיר הוא {expected_pay:.2f} ולתשלום {summary.total_pay}")
    return problems


def _check_type_a_summary(report: AttendanceReport) -> list[str]:
    problems = []
    expected = build_summary(report.rows)
    actual = report.summary
    for field in ("work_days", "total_hours", "total_break",
                  "total_100", "total_125", "total_150", "total_shabbat"):
        want, got = getattr(expected, field), getattr(actual, field)
        if isinstance(want, float):
            different = abs(want - got) > HOURS_TOLERANCE
        else:
            different = want != got
        if different:
            problems.append(f"סיכום: {field} הוא {got} ובשורות {want}")
    return problems


# בדיקת הסיכום לפי סוג הדו"ח. סוג חדש = פונקציה ושורה אחת כאן
SUMMARY_CHECKS: dict[ReportType, Callable[[AttendanceReport], list[str]]] = {
    ReportType.TYPE_A: _check_type_a_summary,
    ReportType.TYPE_B: _check_type_b_summary,
}


def check_report(report: AttendanceReport) -> list[str]:
    problems = []

    for index, row in enumerate(report.rows, start=1):
        problems += [f"שורה {index}: {message}" for message in check_row(row)]

    dates = [row.date for row in report.rows if row.date is not None]
    if any(later <= earlier for earlier, later in zip(dates, dates[1:])):
        problems.append("התאריכים בדו\"ח אינם עולים")

    return problems + SUMMARY_CHECKS[report.report_type](report)
