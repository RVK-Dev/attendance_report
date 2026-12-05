"""parsing/parsers.py - בחירת הפרסר לפי סוג הדו"ח (טקסט בלבד, בלי OCR)."""
from attendance_report.domain.models import ReportType
from attendance_report.parsing.parser_base import BaseParser
from attendance_report.parsing.type_a_parser import TypeAParser
from attendance_report.parsing.type_b_parser import TypeBParser

PARSERS: dict[ReportType, type[BaseParser]] = {
    ReportType.TYPE_A: TypeAParser,
    ReportType.TYPE_B: TypeBParser,
}


def get_parser(report_type: ReportType) -> BaseParser:
    return PARSERS[report_type]()
