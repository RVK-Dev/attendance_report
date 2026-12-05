"""generation/type_b_layout.py - הפריסה של דו"ח סוג B (כרטיס עובד חודשי).

מראה המקור: תיבת סיכום למעלה (ימי עבודה, שעות, מחיר לשעה, סה"כ לתשלום), כותרת
"כרטיס עובד לחודש", וטבלה של שש עמודות. כל התאים מוקפים בקווים, ושורת שבת אפורה.
יום בלי עבודה הוא שורה עם תאים ריקים (לא מקף: בסוג B ריק פירושו "לא עבד").
"""
from datetime import date, time
from html import escape

from attendance_report.domain.calendar_he import period_label
from attendance_report.domain.models import AttendanceReport, AttendanceRow, ReportSummary

MISSING = "—"      # רק לתאריך שלא הצלחנו לשחזר

STYLE = """
@page { size: A4; margin: 12mm; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: Arial, "Arial Hebrew", Helvetica, sans-serif; font-size: 10.5pt; line-height: 1.1; margin: 0; color: #000; }
.card { width: 62%; margin-right: 8%; padding-top: 8mm; }
table { border-collapse: collapse; width: 100%; margin-bottom: 8px; }
th, td { border: 1.5px solid #000; padding: 0 8px; text-align: center; font-weight: bold; }
.grey { background: #c8c8c8; }
table.info th { width: 68%; }
table.info td.blank { height: 14px; }
table.period td { width: 50%; }
table.days thead { display: table-header-group; }
tr { break-inside: avoid; page-break-inside: avoid; }
table.days td.notes { width: 24%; }
table.days tr.shabbat td { background: #c8c8c8; }
.footer { margin-top: 18px; font-size: 9pt; color: #777; font-weight: normal; }
"""

ROW_HEADERS = ("תאריך", "יום בשבוע", "שעת כניסה", "שעת יציאה", "סה\"כ שעות", "הערות")


# ---------- פורמט ----------

def _fmt_date(value: date | None) -> str:
    return MISSING if value is None else f"{value.day}/{value.month}/{value.year % 100:02d}"


def _fmt_time(value: time | None) -> str:
    return "" if value is None else f"{value.hour}:{value.minute:02d}"


def _fmt_hours(value: float | None) -> str:
    return "" if value is None else f"{value:.2f}"


def _fmt_money(value: float | None) -> str:
    # בדף מימין לשמאל הסדר ההגיוני "מספר ואז ₪" מוצג בעין כ-"₪ מספר", כמו במקור
    return MISSING if value is None else f"{value:,.2f} ₪"


# ---------- חלקים ----------

def _row_html(row: AttendanceRow) -> str:
    classes = "day shabbat" if row.weekday == "שבת" else "day"
    cells = [
        _fmt_date(row.date),
        escape(row.weekday) if row.weekday else "",
        _fmt_time(row.entry),
        _fmt_time(row.exit),
        _fmt_hours(row.total_hours),
    ]
    body = "".join(f"<td>{cell}</td>" for cell in cells)
    notes = escape(row.notes) if row.notes else ""
    return f'<tr class="{classes}">{body}<td class="notes">{notes}</td></tr>'


def _info_html(report: AttendanceReport) -> str:
    summary: ReportSummary = report.summary
    employee = escape(report.employee_name) if report.employee_name else ""
    items = [
        ("סה\"כ ימי עבודה לחודש", str(summary.work_days)),
        ("סה\"כ שעות חודשיות", _fmt_hours(summary.total_hours)),
        ("מחיר לשעה", _fmt_money(summary.hourly_rate)),
        ("סה\"כ לתשלום", _fmt_money(summary.total_pay)),
    ]
    lines = "".join(f"<tr><th>{label}</th><td>{value}</td></tr>" for label, value in items)
    return (
        '<table class="info">'
        f'<tr><th class="grey">שם העובד:</th><td>{employee}</td></tr>'
        '<tr><td class="blank" colspan="2"></td></tr>'
        f'{lines}</table>'
    )


def _period(report: AttendanceReport) -> str:
    if report.period_label:
        return escape(report.period_label)
    first_date = next((row.date for row in report.rows if row.date is not None), None)
    return "" if first_date is None else period_label(first_date)


class TypeBLayout:
    style = STYLE

    def title(self, report: AttendanceReport) -> str:
        return "כרטיס עובד"

    def body(self, report: AttendanceReport) -> str:
        headers = "".join(f"<th>{name}</th>" for name in ROW_HEADERS)
        rows = "\n".join(_row_html(row) for row in report.rows)
        return (
            '<div class="card">\n'
            f'{_info_html(report)}\n'
            f'<table class="period"><tr><td class="grey">כרטיס עובד לחודש:</td><td class="grey">{_period(report)}</td></tr></table>\n'
            f'<table class="days">\n<thead><tr>{headers}</tr></thead>\n<tbody>\n{rows}\n</tbody>\n</table>\n'
            '</div>\n'
        )
