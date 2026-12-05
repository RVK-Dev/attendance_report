"""generation/type_a_layout.py - הפריסה של דו"ח סוג A (טבלה רחבה עם הפסקה ועמודות אחוזים).

הפריסה יודעת לבנות רק את גוף הדף. המעטפת (html, head, כיתוב תחתון) ב-html_renderer.py.
"""
from datetime import date, time, timedelta
from html import escape

from attendance_report.domain.models import AttendanceReport, AttendanceRow, ReportSummary

MISSING = "—"   # מוצג כשערך חסר (None), כדי שיהיה ברור שזה לא אפס

STYLE = """
@page { size: A4; margin: 12mm; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: Arial, "Arial Hebrew", Helvetica, sans-serif; font-size: 12pt; line-height: 1.15; margin: 0; color: #000; }
.company { font-weight: bold; font-size: 15pt; margin: 0 0 4px 0; }
.employee { height: 24px; }
table { border-collapse: collapse; }
table.days { width: 100%; }
table.days thead { display: table-header-group; }
tr { break-inside: avoid; page-break-inside: avoid; }
table.days th { font-weight: bold; border: 1.5px solid #000; padding: 1px 5px; text-align: center; white-space: nowrap; }
table.days th.grey { background: #bdbdbd; }
table.days td { padding: 1px 6px; text-align: right; white-space: nowrap; }
table.days td.shabbat { background: #9a9a9a; }
table.days tr.totals td { padding-top: 3px; }
table.summary { margin-top: 10px; width: 36%; break-inside: avoid; page-break-inside: avoid; }
table.summary th, table.summary td { border: 1px solid #000; padding: 1px 8px; font-weight: normal; text-align: right; }
.footer { margin-top: 18px; font-size: 9pt; color: #777; }
"""

ROW_HEADERS = ("תאריך", "יום", "מקום עבודה", "כניסה", "יציאה", "הפסקה", "סה\"כ",
               "100%", "125%", "150%", "שבת")


# ---------- פורמט של ערכים בודדים ----------

def _fmt_time(value: time | None) -> str:
    return MISSING if value is None else value.strftime("%H:%M")


def _fmt_duration(value: timedelta | None) -> str:
    if value is None:
        return MISSING
    minutes = int(value.total_seconds() // 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _fmt_date(value: date | None) -> str:
    return MISSING if value is None else value.strftime("%d/%m/%Y")


def _fmt_number(value: float | int | None) -> str:
    """6.50 (שתי ספרות), כמו בשורות הדו"ח."""
    return MISSING if value is None else f"{value:.2f}"


def _fmt_compact(value: float | int | None) -> str:
    """143 / 6.5 / 0 (בלי אפסים מיותרים), כמו בתיבת הסיכום."""
    if value is None:
        return MISSING
    return f"{value:.2f}".rstrip("0").rstrip(".") or "0"


def _fmt_text(value: str | None) -> str:
    return MISSING if value is None else escape(value)


def _cells(values: list[str], tag: str = "td") -> str:
    return "".join(f"<{tag}>{value}</{tag}>" for value in values)


# ---------- בניית החלקים ----------

def _weekday_cell(row: AttendanceRow) -> str:
    if row.weekday == "שבת":
        return '<td class="shabbat">שבת</td>'
    if row.weekday is None:
        return f"<td>{MISSING}</td>"
    return f"<td>יום {escape(row.weekday)}</td>"


def _row_html(row: AttendanceRow) -> str:
    before = _cells([_fmt_date(row.date)])
    after = _cells([
        _fmt_text(row.location),
        _fmt_time(row.entry),
        _fmt_time(row.exit),
        _fmt_duration(row.break_duration),
        _fmt_number(row.total_hours),
        _fmt_number(row.hours_100),
        _fmt_number(row.hours_125),
        _fmt_number(row.hours_150),
        _fmt_number(row.hours_shabbat),
    ])
    return f'<tr class="day">{before}{_weekday_cell(row)}{after}</tr>'


def _header_html() -> str:
    cells = "".join(
        f'<th class="grey">{name}</th>' if name == "יום" else f"<th>{name}</th>"
        for name in ROW_HEADERS
    )
    return f"<tr>{cells}</tr>"


def _totals_html(summary: ReportSummary) -> str:
    """שורת הסכומים מתחת לטבלה: מספר ימים מתחת לתאריך, והשאר מתחת לעמודות."""
    values = [
        _fmt_compact(summary.work_days), "", "", "", "",
        _fmt_duration(summary.total_break),
        _fmt_number(summary.total_hours),
        _fmt_number(summary.total_100),
        _fmt_number(summary.total_125),
        _fmt_number(summary.total_150),
        _fmt_number(summary.total_shabbat),
    ]
    return f'<tr class="totals">{_cells(values)}</tr>'


def _summary_html(summary: ReportSummary) -> str:
    items = [
        ("ימים", summary.work_days),
        ("סה\"כ שעות", summary.total_hours),
        ("שעות 100%", summary.total_100),
        ("שעות 125%", summary.total_125),
        ("שעות 150%", summary.total_150),
        ("שבת 150%", summary.total_shabbat),
        ("בונוס", summary.bonus),
        ("נסיעות", summary.travel),
    ]
    lines = "".join(
        f"<tr><th>{label}</th><td>{_fmt_compact(value)}</td></tr>" for label, value in items
    )
    return f'<table class="summary">{lines}</table>'


class TypeALayout:
    style = STYLE

    def title(self, report: AttendanceReport) -> str:
        return escape(report.company_name) if report.company_name else "דו\"ח נוכחות"

    def body(self, report: AttendanceReport) -> str:
        title = self.title(report)
        rows = "\n".join(_row_html(row) for row in report.rows)
        employee = escape(report.employee_name) if report.employee_name else ""
        return (
            f'<p class="company">{title}</p>\n'
            f'<div class="employee">{employee}</div>\n'
            f'<table class="days">\n<thead>{_header_html()}</thead>\n<tbody>\n{rows}\n{_totals_html(report.summary)}\n</tbody>\n</table>\n'
            f'{_summary_html(report.summary)}\n'
        )
