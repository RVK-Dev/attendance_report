"""tests/test_type_a_parser.py - בדיקות לפרסור של סוג A."""
from datetime import date, time, timedelta
from pathlib import Path

import pytest

from attendance_report.parsing.type_a_parser import TypeAParser, parse_row

FIXTURES = Path(__file__).parent / "fixtures"

# שורות כמו בפלט ה-OCR. הסדר: תאריך, יום, מקום, כניסה, יציאה, הפסקה, סה"כ, 100%, 125%, 150%, שבת
REGULAR_LINE = "82 גליליון יומראשון 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00"
SHABBAT_LINE = "08/10/02 גליליון שקק 08:00 15:00 00:30 6.50 0.00 0.00 0.00 6.50"
# אותו סוג שורה בסדר ההפוך (כמו ב-a_r_25): שבת, 150%, 125%, 100%, סה"כ, הפסקה, יציאה, כניסה
LTR_LINE = "0.00 0.00 0.00 7.50 7.50 00:30 16:00 08:00 יום רביעי גונן 83"
LTR_SHABBAT_LINE = "6.50 0.00 0.00 0.00 6.50 00:30 15:00 08:00 שבת גונן 08/10/2022"
FULL_DATE_LINE = "17/10/2022 גליליון יום שני 08:00 15:00 00:30 6.50 0.00 0.00 6.50 0.00"


def test_regular_row():
    row = parse_row(REGULAR_LINE)
    assert row.entry == time(8, 0)
    assert row.exit == time(15, 0)
    assert row.break_duration == timedelta(minutes=30)
    assert row.total_hours == 6.5
    assert row.hours_100 == 6.5
    assert row.hours_shabbat == 0.0
    assert row.weekday == "ראשון"
    assert row.date is None          # "82" משובש - לא מנחשים תאריך


def test_shabbat_hours_are_read_from_first_column():
    row = parse_row(SHABBAT_LINE)
    assert row.hours_shabbat == 6.5
    assert row.hours_100 == 0.0
    assert row.date is None          # שנה בת 2 ספרות - לא תאריך ודאי


def test_reversed_column_order_is_parsed():
    row = parse_row(LTR_LINE)
    assert row.entry == time(8, 0)
    assert row.exit == time(16, 0)
    assert row.break_duration == timedelta(minutes=30)
    assert row.total_hours == 7.5
    assert row.hours_100 == 7.5
    assert row.hours_shabbat == 0.0
    assert row.weekday == "רביעי"


def test_reversed_order_shabbat_row():
    row = parse_row(LTR_SHABBAT_LINE)
    assert row.hours_shabbat == 6.5
    assert row.hours_100 == 0.0
    assert row.date == date(2022, 10, 8)


def test_full_date_is_parsed():
    row = parse_row(FULL_DATE_LINE)
    assert row.date == date(2022, 10, 17)
    assert row.hours_150 == 6.5


@pytest.mark.parametrize(
    "line",
    ["ימים 22", "22 0 143.00 117.00 0.00 6.50 19.50", "", "תאריך יום מקום כניסה"],
)
def test_non_data_lines_return_none(line):
    assert parse_row(line) is None


def test_row_is_frozen():
    row = parse_row(REGULAR_LINE)
    with pytest.raises(Exception):
        row.total_hours = 99.0


def test_summary_is_computed_from_rows():
    report = TypeAParser().parse("\n".join([REGULAR_LINE, SHABBAT_LINE, FULL_DATE_LINE]))
    assert len(report.rows) == 3
    assert report.summary.work_days == 3
    assert report.summary.total_hours == 19.5
    assert report.summary.total_100 == 6.5
    assert report.summary.total_150 == 6.5
    assert report.summary.total_shabbat == 6.5


# הבדיקה האמיתית: מול העובדות שרואים ב-PDF המקורי (ימים וסה"כ שעות)
@pytest.mark.parametrize(
    "filename, days, total_hours",
    [
        ("a_r_9_raw.txt", 22, 143.0),
        ("a_r_25_raw.txt", 15, 110.5),
    ],
)
def test_real_files_match_pdf_summary(filename, days, total_hours):
    text = (FIXTURES / filename).read_text(encoding="utf-8")
    report = TypeAParser().parse(text)
    assert report.summary.work_days == days
    assert report.summary.total_hours == total_hours


# ---------- מקום עבודה: נקבע ברוב, כי ה-OCR משבש אותו אחרת בכל שורה ----------
NOISY_LOCATION_LINES = [
    "82 גליליון יומראשון 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00",
    "882 גליליון ישישי 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00",
    "08/10/02 גליליון שקק 08:00 15:00 00:30 6.50 0.00 0.00 0.00 6.50",
    "2 גליל|ק שש 09:00 16:00 00:30 6.50 0.00 0.00 0.00 6.50",
    "2 גליליון יום חמישי 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00",
]


def test_location_is_taken_by_majority_and_fixes_noisy_rows():
    report = TypeAParser().parse("\n".join(NOISY_LOCATION_LINES))
    assert [row.location for row in report.rows] == ["גליליון"] * 5


def test_location_works_when_columns_are_in_reversed_order():
    lines = [
        "0.00 0.00 0.00 7.50 7.50 00:30 16:00 08:00 יום רביעי גונן 83",
        "0.00 0.00 0.00 7.50 7.50 00:30 16:00 08:00 יום חמישי גונן 873",
        "0.00 0.00 0.00 7.50 7.50 00:30 16:00 08:00 יום ראשון גונן 873",
        "0.00 0.00 0.00 7.50 7.50 00:30 16:00 08:00 יום שלישי גון 3",
    ]
    report = TypeAParser().parse("\n".join(lines))
    assert [row.location for row in report.rows] == ["גונן"] * 4


def test_location_is_none_when_there_is_not_enough_evidence():
    report = TypeAParser().parse("\n".join(NOISY_LOCATION_LINES[:2]))
    assert all(row.location is None for row in report.rows)


# ---------- תאריכים (נקראים בנפרד ומועברים לפרסר) ----------
THREE_ROWS = "\n".join([
    "2 גליליון יום ראשון 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00",
    "2 גליליון יום שישי 08:00 15:00 00:30 6.50 6.50 0.00 0.00 0.00",
    "2 גליליון ישבת 08:00 15:00 00:30 6.50 0.00 0.00 0.00 6.50",
])


def test_dates_are_attached_by_order_and_weekday_is_derived_from_them():
    dates = [date(2022, 10, 2), date(2022, 10, 7), date(2022, 10, 8)]
    report = TypeAParser().parse(THREE_ROWS, dates=dates)
    assert [row.date for row in report.rows] == dates
    assert [row.weekday for row in report.rows] == ["ראשון", "שישי", "שבת"]


def test_dates_are_not_attached_if_counts_differ():
    report = TypeAParser().parse(THREE_ROWS, dates=[date(2022, 10, 2), date(2022, 10, 7)])
    assert all(row.date is None for row in report.rows)


def test_dates_are_not_attached_if_they_do_not_increase():
    dates = [date(2022, 10, 7), date(2022, 10, 2), date(2022, 10, 8)]
    report = TypeAParser().parse(THREE_ROWS, dates=dates)
    assert all(row.date is None for row in report.rows)


# ---------- בונוס ונסיעות ----------
def test_bonus_and_travel_are_read_from_their_labels():
    text = THREE_ROWS + "\nבונוס 0\n| 0| = נסיעות\n"
    summary = TypeAParser().parse(text).summary
    assert summary.bonus == 0.0
    assert summary.travel == 0.0


def test_bonus_and_travel_are_none_when_labels_are_missing():
    summary = TypeAParser().parse(THREE_ROWS).summary
    assert summary.bonus is None
    assert summary.travel is None


def test_text_without_data_rows_is_a_parse_error():
    from attendance_report.errors import ParseError
    with pytest.raises(ParseError):
        TypeAParser().parse("זה סתם טקסט בלי שורות נתונים")
