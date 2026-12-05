"""transformation/rules.py - כללי השינוי. כל כלל הוא פונקציה קטנה, בלי אקראיות.

האקראיות (seed) נמצאת ב-transformer.py, ואלה רק מקבלות ערך ומחזירות שורה חדשה.
כלל שלא יכול להתבצע (למשל היציאה תחרוג מהיום) מחזיר את השורה כמו שהיא.
"""
from dataclasses import replace

from attendance_report.domain.models import AttendanceRow
from attendance_report.domain.timeutil import DAY_MINUTES, minutes_of_day, time_from_minutes

HOUR_COLUMNS = ("hours_100", "hours_125", "hours_150", "hours_shabbat")


def is_shabbat_row(row: AttendanceRow) -> bool:
    """לפי עמודת השבת. שם היום משובש ב-OCR ולכן לא סומכים עליו לבד."""
    return (row.hours_shabbat or 0) > 0 or row.weekday == "שבת"


def remove_shabbat(rows: list[AttendanceRow]) -> list[AttendanceRow]:
    """כאילו העובד לא עבד בשבת: שורות השבת נעלמות (כמו ב-PDF, שבו ימים בלי עבודה לא מופיעים)."""
    return [row for row in rows if not is_shabbat_row(row)]


def shift_row(row: AttendanceRow, minutes: int) -> AttendanceRow:
    """מזיז כניסה ויציאה יחד. אורך היום והסה"כ לא משתנים."""
    if row.entry is None or row.exit is None:
        return row
    new_entry = minutes_of_day(row.entry) + minutes
    new_exit = minutes_of_day(row.exit) + minutes
    if new_entry < 0 or new_exit >= DAY_MINUTES:
        return row
    return replace(row, entry=time_from_minutes(new_entry), exit=time_from_minutes(new_exit))


def change_length(row: AttendanceRow, delta_minutes: int) -> AttendanceRow:
    """מזיז את שעת היציאה ומחשב מחדש את הסה"כ.

    השעות נשארות בעמודה שבה ישבו (100% נשאר 100%). אם השעות מפוזרות על
    יותר מעמודה אחת, אין לנו חוק חלוקה, ולכן השורה נשארת כמו שהיא.
    """
    if row.entry is None or row.exit is None or row.break_duration is None:
        return row

    new_exit = minutes_of_day(row.exit) + delta_minutes
    if not (minutes_of_day(row.entry) < new_exit < DAY_MINUTES):
        return row
    break_minutes = int(row.break_duration.total_seconds() // 60)
    worked_minutes = new_exit - minutes_of_day(row.entry) - break_minutes
    if worked_minutes <= 0:
        return row

    filled = [name for name in HOUR_COLUMNS if (getattr(row, name) or 0) > 0]
    if len(filled) != 1:
        return row

    total = round(worked_minutes / 60, 2)
    updates = {name: 0.0 for name in HOUR_COLUMNS}
    updates[filled[0]] = total
    return replace(row, exit=time_from_minutes(new_exit), total_hours=total, **updates)
