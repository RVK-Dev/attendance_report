"""transformation/base.py - הטרנספורמציה: הקשר (Transformer) ואסטרטגיות (TransformStrategy).

Transformer מכיל את הזרימה, והיא זהה לכל סוג דו"ח: להסיר שבת, לעבור על כל שורה,
להזיז שעות ולשנות אורך יום לפי seed, ולבנות סיכום חדש.
שלושה צעדים תלויים בסוג הדו"ח, ואותם מחליפים באסטרטגיה (Strategy) שנבחרת לפי הסוג:
    drop_shabbat    - איך "העובד לא עבד בשבת" נראה בדו"ח
    change_length   - מה משתנה בשורה כשמזיזים יציאה
    rebuild_summary - איך הסיכום מתעדכן
"""
import random
from abc import ABC, abstractmethod
from dataclasses import replace

from attendance_report.config import NO_CHANGES, TransformRules
from attendance_report.domain.models import AttendanceReport, AttendanceRow, ReportSummary
from attendance_report.transformation.rules import shift_row


__all__ = ["NO_CHANGES", "TransformRules", "TransformStrategy", "Transformer"]


class TransformStrategy(ABC):
    """הצעדים שתלויים בסוג הדו"ח."""

    @abstractmethod
    def drop_shabbat(self, rows: list[AttendanceRow]) -> list[AttendanceRow]: ...

    @abstractmethod
    def change_length(self, row: AttendanceRow, delta_minutes: int) -> AttendanceRow: ...

    @abstractmethod
    def rebuild_summary(
        self, original: AttendanceReport, new_rows: list[AttendanceRow]
    ) -> ReportSummary: ...


class Transformer:
    def __init__(self, strategy: TransformStrategy):
        self.strategy = strategy

    def transform(
        self, report: AttendanceReport, seed: int = 0, rules: TransformRules | None = None
    ) -> AttendanceReport:
        """מחזירה דו"ח חדש (כולל השורות והסיכום). אותו קלט ואותו seed נותנים אותו פלט."""
        rules = rules or TransformRules()
        rng = random.Random(seed)    # מופע משלנו, לא random הגלובלי

        rows = list(report.rows)
        if rules.remove_shabbat:
            rows = self.strategy.drop_shabbat(rows)

        max_steps = rules.max_shift_minutes // rules.shift_step_minutes
        new_rows = []
        for row in rows:
            # בכל שורה מוציאים תמיד אותם שלושה ערכים אקראיים, גם אם לא משתמשים בהם,
            # כדי ששינוי של כלל אחד לא יזיז את כל התוצאות של השורות שאחריו
            shift = rng.randint(-max_steps, max_steps) * rules.shift_step_minutes
            wants_length_change = rng.random() < rules.length_change_probability
            delta = rng.choice(rules.length_deltas)

            row = shift_row(row, shift)
            if wants_length_change:
                row = self.strategy.change_length(row, delta)
            new_rows.append(replace(row))

        return replace(
            report, rows=tuple(new_rows), summary=self.strategy.rebuild_summary(report, new_rows)
        )
