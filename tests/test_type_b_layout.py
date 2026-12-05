"""tests/test_type_b_layout.py - גנרוט HTML לדו"ח סוג B."""
from dataclasses import replace
from pathlib import Path

from attendance_report.generation.html_renderer import HtmlRenderer
from attendance_report.parsing.type_b_parser import TypeBParser

FIXTURES = Path(__file__).parent / "fixtures"


def load(filename):
    return TypeBParser().parse((FIXTURES / filename).read_text(encoding="utf-8"))


def render(filename="b5_cells_noisy.txt", **kwargs):
    return HtmlRenderer(**kwargs).render(load(filename))


def test_page_is_rtl_hebrew():
    html = render()
    assert 'dir="rtl"' in html and 'lang="he"' in html


def test_one_table_row_per_calendar_day():
    assert render().count('<tr class="day') == 31
    assert render("b10_cells_noisy.txt").count('<tr class="day') == 31


def test_saturdays_are_grey_rows():
    assert render().count('class="day shabbat"') == 5                 # 3, 10, 17, 24/9 ו-1/10
    assert render("b10_cells_noisy.txt").count('class="day shabbat"') == 4


def test_has_the_six_columns_of_the_original():
    html = render()
    for name in ("תאריך", "יום בשבוע", "שעת כניסה", "שעת יציאה", "סה\"כ שעות", "הערות"):
        assert f"<th>{name}</th>" in html


def test_work_day_is_formatted_like_the_original():
    html = render()
    assert "<td>1/9/22</td><td>חמישי</td><td>8:30</td><td>12:00</td><td>3.50</td>" in html


def test_non_working_day_has_empty_cells_and_no_dash():
    html = render()
    assert "<td>3/9/22</td><td>שבת</td><td></td><td></td><td></td>" in html


def test_summary_box_formats_money_and_hours():
    html = render()
    assert "<th>סה\"כ ימי עבודה לחודש</th><td>20</td>" in html
    assert "<th>סה\"כ שעות חודשיות</th><td>84.00</td>" in html
    assert "<td>30.65 ₪</td>" in html
    assert "<td>2,574.60 ₪</td>" in html


def test_period_title_is_taken_from_the_first_date():
    assert ">ספט-22<" in render()
    assert ">ינו-23<" in render("b10_cells_noisy.txt")


def test_notes_and_employee_name_are_escaped():
    report = load("b5_cells_noisy.txt")
    noted = replace(report.rows[0], notes="<b>חג</b>")
    html = HtmlRenderer().render(replace(report, rows=(noted,) + report.rows[1:], employee_name="<i>x</i>"))
    assert "<b>חג</b>" not in html and "&lt;b&gt;" in html
    assert "<i>x</i>" not in html


def test_footer_is_shared_with_type_a():
    assert "וריאציה מחוללת" in render(footer="וריאציה מחוללת")

