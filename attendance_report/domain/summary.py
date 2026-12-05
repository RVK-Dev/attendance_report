"""domain/summary.py - חישוב שורת הסיכום מתוך שורות הדו"ח (סוג A).

המקום הזה משותף לפרסור ולטרנספורמציה: אחרי כל שינוי בשורות הסיכום מחושב מחדש.
"""
from datetime import timedelta

from attendance_report.domain.models import AttendanceRow, ReportSummary


def build_summary(rows: list[AttendanceRow] | tuple[AttendanceRow, ...]) -> ReportSummary:
    def total(field: str) -> float:
        return round(sum(getattr(row, field) for row in rows), 2)

    return ReportSummary(
        work_days=len(rows),
        total_hours=total("total_hours"),
        total_break=sum((row.break_duration for row in rows), timedelta()),
        total_100=total("hours_100"),
        total_125=total("hours_125"),
        total_150=total("hours_150"),
        total_shabbat=total("hours_shabbat"),
        bonus=None,     # עדיין לא נקרא מה-OCR
        travel=None,
    )
