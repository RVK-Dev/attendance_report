"""tests/test_pdf_export.py - המרת HTML ל-PDF. מדלג אם אין Edge או Chrome במחשב."""
import pytest

from attendance_report.generation.html_renderer import HtmlRenderer
from attendance_report.generation.pdf_export import find_browser, html_to_pdf
from attendance_report.parsing.type_a_parser import TypeAParser

SAMPLE = "2 גליליון יום ראשון 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00"


@pytest.mark.skipif(find_browser() is None, reason="לא נמצא Edge או Chrome")
def test_html_is_converted_to_a_real_pdf(tmp_path):
    html_file = tmp_path / "report.html"
    html_file.write_text(HtmlRenderer().render(TypeAParser().parse(SAMPLE)), encoding="utf-8")

    pdf_file = html_to_pdf(html_file, tmp_path / "report.pdf")

    assert pdf_file.exists()
    assert pdf_file.read_bytes().startswith(b"%PDF")
