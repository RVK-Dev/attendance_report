"""tests/test_parsers.py - בחירת פרסר לפי סוג, ושלד הפרסור המשותף."""
from pathlib import Path

import pytest

from attendance_report.domain.models import ReportType
from attendance_report.parsing.parser_base import BaseParser
from attendance_report.parsing.parsers import get_parser
from attendance_report.parsing.type_a_parser import TypeAParser
from attendance_report.parsing.type_b_parser import TypeBParser

FIXTURES = Path(__file__).parent / "fixtures"


def test_factory_returns_the_matching_parser():
    assert isinstance(get_parser(ReportType.TYPE_A), TypeAParser)
    assert isinstance(get_parser(ReportType.TYPE_B), TypeBParser)


def test_both_parsers_share_the_base_class():
    assert issubclass(TypeAParser, BaseParser)
    assert issubclass(TypeBParser, BaseParser)


def test_base_class_cannot_be_used_directly():
    with pytest.raises(TypeError):
        BaseParser()


def test_parse_is_defined_once_in_the_base_class():
    assert "parse" not in vars(TypeAParser)
    assert "parse" not in vars(TypeBParser)


def test_report_type_is_set_by_the_shared_parse():
    type_b_text = (FIXTURES / "b5_cells_noisy.txt").read_text(encoding="utf-8")
    type_a_text = "2 גליליון יום ראשון 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00"
    assert get_parser(ReportType.TYPE_B).parse(type_b_text).report_type is ReportType.TYPE_B
    assert get_parser(ReportType.TYPE_A).parse(type_a_text).report_type is ReportType.TYPE_A


def test_type_a_company_name_comes_from_the_header_hook():
    text = 'נ.ע. הנשר כח אדם בע"מ\n2 גליליון יום ראשון 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00'
    assert "הנשר" in get_parser(ReportType.TYPE_A).parse(text).company_name


def test_type_b_has_no_header_fields():
    text = (FIXTURES / "b5_cells_noisy.txt").read_text(encoding="utf-8")
    assert get_parser(ReportType.TYPE_B).parse(text).company_name is None
