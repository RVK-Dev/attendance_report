"""parsing/parser_base.py - השלד המשותף לכל הפרסרים (Template Method).

parse() קובעת את הסדר, והוא זהה לכל סוג דו"ח:
    1. לפרסר את השורות           parse_rows       (שונה בכל סוג)
    2. לבנות סיכום               build_summary    (שונה בכל סוג)
    3. לקרוא כותרת (אם יש)       header_fields    (ברירת מחדל: אין)
    4. להרכיב AttendanceReport   (משותף)

תאריכים שנקראו בנפרד מהתמונה אפשר להעביר ב-dates. פרסר שלא צריך אותם
(B משחזר לבד) מתעלם מהם.
"""
from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import date

from attendance_report.errors import ParseError
from attendance_report.domain.models import (
    AttendanceReport,
    AttendanceRow,
    ReportSummary,
    ReportType,
)


class BaseParser(ABC):
    report_type: ReportType

    def parse(self, raw_text: str, dates: Sequence[date] | None = None) -> AttendanceReport:
        rows = self.parse_rows(raw_text, dates)
        if not rows:
            raise ParseError("לא נמצאה אף שורת נתונים בדו\"ח (בדקי את איכות ה-OCR)")
        return AttendanceReport(
            report_type=self.report_type,
            rows=tuple(rows),
            summary=self.build_summary(raw_text, rows),
            **self.header_fields(raw_text),
        )

    @abstractmethod
    def parse_rows(self, raw_text: str, dates: Sequence[date] | None) -> list[AttendanceRow]: ...

    @abstractmethod
    def build_summary(self, raw_text: str, rows: list[AttendanceRow]) -> ReportSummary: ...

    def header_fields(self, raw_text: str) -> dict:
        """שדות כותרת של AttendanceReport (company_name, employee_name, period_label)."""
        return {}
