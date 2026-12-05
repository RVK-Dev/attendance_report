"""transformation/type_b_strategy.py - אסטרטגיית השינוי של דו"ח סוג B.

בסוג B יש רק כניסה, יציאה וסה"כ שעות לכל יום, ובסיכום: ימים, שעות, מחיר לשעה
וסה"כ לתשלום. הסיכום של המקור לא תמיד שווה בדיוק לסכום השורות (עיגול, ובספטמבר 2022
גם ימי העבודה בסיכום שונים ממספר השורות), ולכן הוא מתעדכן לפי ההפרש בין השורות
החדשות לישנות, ולא מחושב מאפס. כך דו"ח בלי שינויים נשאר זהה למקור.
"""
from dataclasses import replace

from attendance_report.domain.models import AttendanceReport, AttendanceRow, ReportSummary
from attendance_report.transformation.base import TransformStrategy
from attendance_report.domain.timeutil import DAY_MINUTES, minutes_of_day, time_from_minutes
from attendance_report.transformation.rules import is_shabbat_row


def _hours(rows) -> float:
    return sum(row.total_hours or 0 for row in rows)


def _worked(rows) -> int:
    return sum(1 for row in rows if row.total_hours is not None)


class TypeBStrategy(TransformStrategy):
    def drop_shabbat(self, rows: list[AttendanceRow]) -> list[AttendanceRow]:
        # ב-B כל ימי החודש מופיעים, ולכן יום שבת בלי עבודה הוא שורה ריקה
        return [
            replace(row, entry=None, exit=None, total_hours=None)
            if is_shabbat_row(row) and row.total_hours is not None else row
            for row in rows
        ]

    def change_length(self, row: AttendanceRow, delta_minutes: int) -> AttendanceRow:
        if row.entry is None or row.exit is None:
            return row
        new_exit = minutes_of_day(row.exit) + delta_minutes
        if not (minutes_of_day(row.entry) < new_exit < DAY_MINUTES):
            return row
        total = round((new_exit - minutes_of_day(row.entry)) / 60, 2)
        return replace(row, exit=time_from_minutes(new_exit), total_hours=total)

    def rebuild_summary(self, original: AttendanceReport, new_rows: list[AttendanceRow]) -> ReportSummary:
        summary = original.summary
        hours_change = _hours(new_rows) - _hours(original.rows)

        total_pay = summary.total_pay
        if total_pay is not None and summary.hourly_rate is not None:
            total_pay = round(total_pay + hours_change * summary.hourly_rate, 2)

        return replace(
            summary,
            work_days=summary.work_days + _worked(new_rows) - _worked(original.rows),
            total_hours=round(summary.total_hours + hours_change, 2),
            total_pay=total_pay,
        )
