"""transformation/type_a_strategy.py - אסטרטגיית השינוי של דו"ח סוג A."""
from dataclasses import replace

from attendance_report.domain.models import AttendanceReport, AttendanceRow, ReportSummary
from attendance_report.domain.summary import build_summary
from attendance_report.transformation.base import TransformStrategy
from attendance_report.transformation.rules import change_length, remove_shabbat


class TypeAStrategy(TransformStrategy):
    def drop_shabbat(self, rows: list[AttendanceRow]) -> list[AttendanceRow]:
        # ב-A ימים בלי עבודה לא מופיעים בדו"ח, ולכן שורות שבת נעלמות
        return remove_shabbat(rows)

    def change_length(self, row: AttendanceRow, delta_minutes: int) -> AttendanceRow:
        # השעות נשארות בעמודה שבה ישבו (100%/125%/150%/שבת)
        return change_length(row, delta_minutes)

    def rebuild_summary(self, original: AttendanceReport, new_rows: list[AttendanceRow]) -> ReportSummary:
        # הסיכום מחושב מחדש מהשורות. בונוס ונסיעות לא תלויים בשעות
        return replace(
            build_summary(new_rows),
            bonus=original.summary.bonus,
            travel=original.summary.travel,
        )
