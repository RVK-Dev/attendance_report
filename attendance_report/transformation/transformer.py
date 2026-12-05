"""transformation/transformer.py - נקודת הכניסה לטרנספורמציה.

transform בוחרת אסטרטגיה לפי סוג הדו"ח (STRATEGIES) ומריצה אותה בתוך Transformer.
כדי להוסיף סוג חדש כותבים אסטרטגיה ומוסיפים שורה אחת ב-STRATEGIES.
אין if על הסוג באף מקום אחר.
"""
from attendance_report.domain.models import AttendanceReport, ReportType
from attendance_report.transformation.base import (
    NO_CHANGES, TransformRules, TransformStrategy, Transformer,
)
from attendance_report.transformation.type_a_strategy import TypeAStrategy
from attendance_report.transformation.type_b_strategy import TypeBStrategy

__all__ = ["NO_CHANGES", "TransformRules", "get_transformer", "transform"]

STRATEGIES: dict[ReportType, type[TransformStrategy]] = {
    ReportType.TYPE_A: TypeAStrategy,
    ReportType.TYPE_B: TypeBStrategy,
}


def get_transformer(report_type: ReportType) -> Transformer:
    return Transformer(STRATEGIES[report_type]())


def transform(
    report: AttendanceReport, seed: int = 0, rules: TransformRules | None = None
) -> AttendanceReport:
    """מקבלת דו"ח ומחזירה דו"ח חדש (אובייקט נפרד, כולל השורות והסיכום)."""
    return get_transformer(report.report_type).transform(report, seed=seed, rules=rules)
