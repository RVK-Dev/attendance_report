"""tests/test_html_renderer.py - בדיקות לגנרוט HTML (שלבים 4 ו-6)."""
from dataclasses import replace

from attendance_report.generation.html_renderer import HtmlRenderer
from attendance_report.parsing.type_a_parser import TypeAParser

SAMPLE = "\n".join([
    "82 גליליון יומראשון 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00",
    "17/10/2022 גליליון יום שני 08:00 15:00 00:30 6.50 0.00 0.00 6.50 0.00",
])


def make_report():
    return TypeAParser().parse(SAMPLE)


def render(report=None, **kwargs):
    return HtmlRenderer(**kwargs).render(report or make_report())


def test_page_is_rtl_hebrew():
    html = render()
    assert 'dir="rtl"' in html
    assert 'lang="he"' in html


def test_one_table_row_per_day():
    assert render().count('<tr class="day">') == 2


def test_missing_value_is_shown_as_dash():
    assert "<td>—</td>" in render()      # לשורה הראשונה אין תאריך


def test_formats_times_break_and_date():
    html = render()
    assert "<td>08:00</td>" in html
    assert "<td>00:30</td>" in html
    assert "<td>17/10/2022</td>" in html


def test_weekday_is_shown_with_the_word_yom():
    assert "<td>יום שני</td>" in render()


def test_saturday_cell_is_grey_and_has_no_yom():
    report = make_report()
    saturday = replace(report.rows[0], weekday="שבת")
    html = render(replace(report, rows=(saturday, report.rows[1])))
    assert '<td class="shabbat">שבת</td>' in html


def test_text_from_ocr_is_escaped():
    html = render(replace(make_report(), company_name="<script>x</script>"))
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_location_column_is_shown():
    lines = ["2 גליליון יום ראשון 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00"] * 3
    html = render(TypeAParser().parse("\n".join(lines)))
    assert "<th>מקום עבודה</th>" in html
    assert "<td>גליליון</td>" in html


def test_there_is_one_totals_row_under_the_table():
    html = render()
    assert html.count('<tr class="totals">') == 1
    assert "<td>00:30</td>" in html.split('<tr class="totals">')[0]


def test_summary_box_uses_compact_numbers_and_missing_bonus_as_dash():
    html = render()
    assert "<th>ימים</th><td>2</td>" in html
    assert "<th>סה\"כ שעות</th><td>13</td>" in html
    assert "<th>שעות 150%</th><td>6.5</td>" in html
    assert "<th>בונוס</th><td>—</td>" in html


def test_footer_is_shown_only_when_given():
    assert 'class="footer"' not in render()
    assert "וריאציה" in render(footer="וריאציה מחוללת")
