"""parsing/type_a_parser.py - שלב 4: מטקסט גולמי של דו"ח סוג A ל-AttendanceReport.

מה שלמדנו מהפלט של ה-OCR:
  * המספרים והשעות אמינים. מקום, יום ותאריך משובשים, ולכן הם נלקחים רק
    כשהזיהוי ודאי, ואחרת נשארים None.
  * סדר העמודות בשורה תלוי בקובץ! ב-a_r_9 ה-OCR קרא מימין לשמאל, וב-a_r_25
    משמאל לימין, ולכן הפרסר מכיר שני סדרים:
        RTL: כניסה, יציאה, הפסקה, סה"כ, 100%, 125%, 150%, שבת
        LTR: שבת, 150%, 125%, 100%, סה"כ, הפסקה, יציאה, כניסה
  * מקום העבודה משובש בכל שורה בצורה אחרת, ולכן הוא נקבע ברוב: המילה העברית
    שחוזרת ביותר שורות (שאינה שם יום), וכל שורה מקבלת אותה אם המילה שלה דומה לה.
  * תאריכים נקראים בנפרד (date_ocr.py) ומועברים ל-parse. כשיש תאריך, שם היום
    נגזר ממנו ולא מה-OCR. בונוס ונסיעות נקראים מהשורות שליד התוויות שלהם.
  * שורת הסיכום מסודרת אחרת בכל קובץ, ולכן בשלב הזה היא מחושבת מהשורות.
"""
import logging
import re
from collections import Counter
from dataclasses import replace
from collections.abc import Sequence
from datetime import date, timedelta
from difflib import SequenceMatcher

from attendance_report.config import LOCATION_MIN_ROWS, LOCATION_MIN_SIMILARITY
from attendance_report.domain.calendar_he import hebrew_weekday
from attendance_report.domain.models import AttendanceRow, ReportSummary, ReportType
from attendance_report.domain.summary import build_summary as summarize_rows
from attendance_report.domain.timeutil import parse_clock, time_from_minutes
from attendance_report.parsing.parser_base import BaseParser
from attendance_report.parsing.text_utils import DECIMAL, strip_direction_marks

logger = logging.getLogger(__name__)


def _num(name: str) -> str:
    """קבוצה בשם שתופסת מספר עשרוני כמו 6.50"""
    return rf"(?P<{name}>\d+\.\d{{2}})"


def _time(name: str) -> str:
    """קבוצה בשם שתופסת שעה כמו 08:00 או 8:00"""
    return rf"(?P<{name}>\d{{1,2}}:\d{{2}})"


def _join(parts: list[str]) -> re.Pattern:
    return re.compile(r"\s+".join(parts))


# שני הסדרים האפשריים של העמודות (ראו בראש הקובץ)
ROW_PATTERNS = (
    _join([_time("entry"), _time("exit"), _time("brk"),
           _num("total"), _num("h100"), _num("h125"), _num("h150"), _num("shabbat")]),
    _join([_num("shabbat"), _num("h150"), _num("h125"), _num("h100"), _num("total"),
           _time("brk"), _time("exit"), _time("entry")]),
)

DATE_PATTERN = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")   # רק תאריך מלא, עם שנה בת 4 ספרות
TIME_ANYWHERE = re.compile(r"\d{1,2}:\d{2}")

# מסודר כך ש"שלישי" ו"שישי" לא יתבלבלו זה בזה
WEEKDAYS = ("שלישי", "רביעי", "חמישי", "שישי", "ראשון", "שני", "שבת")


def _clock(text: str) -> int:
    """שעה כמו 8:30 -> דקות. שעה לא חוקית (25:99 משגיאת OCR) זורקת ValueError, והשורה מדולגת."""
    minutes = parse_clock(text)
    if minutes is None:
        raise ValueError(f"שעה לא חוקית: {text!r}")
    return minutes


def _find_date(line: str) -> date | None:
    match = DATE_PATTERN.search(line)
    if match is None:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _find_weekday(line: str) -> str | None:
    for name in WEEKDAYS:
        if name in line:
            return name
    return None


HEBREW_WORD = re.compile(r"[א-ת]{2,}")


def _is_day_word(word: str) -> bool:
    """יום, או מילה שמכילה שם יום (למשל 'יומראשון' מודבק)."""
    return word == "יום" or any(name in word for name in WEEKDAYS)


def _candidate_words(line: str) -> list[str]:
    return [w for w in HEBREW_WORD.findall(line) if not _is_day_word(w)]


def _find_location(lines_words: list[list[str]]) -> str | None:
    """המילה שחוזרת בהכי הרבה שורות. מקום העבודה חוזר בכל שורה, ויום בשבוע משתנה."""
    counts = Counter(word for words in lines_words for word in set(words))
    if not counts:
        return None
    word, count = counts.most_common(1)[0]
    return word if count >= LOCATION_MIN_ROWS else None


def _snap_location(words: list[str], location: str | None) -> str | None:
    """אם בשורה יש מילה דומה מספיק למקום, השורה מקבלת את המקום (תיקון שגיאות OCR)."""
    if location is None:
        return None
    best = max((SequenceMatcher(None, w, location).ratio() for w in words), default=0.0)
    return location if best >= LOCATION_MIN_SIMILARITY else None


NUMBER = re.compile(r"\d+(?:\.\d+)?")


def _find_labeled_number(text: str, label: str) -> float | None:
    """המספר הראשון בשורה שבה מופיעה התווית (למשל 'בונוס 0'). None אם אין."""
    for line in text.splitlines():
        if label in line:
            numbers = NUMBER.findall(line)
            if numbers:
                return float(numbers[0])
    return None


def _attach_dates(rows: list[AttendanceRow], dates: Sequence[date] | None) -> list[AttendanceRow]:
    """מצמיד תאריכים לשורות לפי הסדר, רק כשהמספרים תואמים והתאריכים עולים."""
    if not dates:
        return rows
    dates = list(dates)
    if len(dates) != len(rows):
        logger.warning("נמצאו %d תאריכים אבל %d שורות - התאריכים לא הוצמדו", len(dates), len(rows))
        return rows
    if any(later <= earlier for earlier, later in zip(dates, dates[1:])):
        logger.warning("התאריכים אינם עולים - לא הוצמדו")
        return rows
    return [replace(row, date=value, weekday=hebrew_weekday(value)) for row, value in zip(rows, dates)]


def parse_row(line: str) -> AttendanceRow | None:
    """שורה אחת -> AttendanceRow, או None אם השורה אינה שורת נתונים תקינה."""
    for pattern in ROW_PATTERNS:
        match = pattern.search(line)
        if match is None:
            continue
        try:
            return AttendanceRow(
                date=_find_date(line),
                weekday=_find_weekday(line),
                entry=time_from_minutes(_clock(match["entry"])),
                exit=time_from_minutes(_clock(match["exit"])),
                total_hours=float(match["total"]),
                break_duration=timedelta(minutes=_clock(match["brk"])),
                hours_100=float(match["h100"]),
                hours_125=float(match["h125"]),
                hours_150=float(match["h150"]),
                hours_shabbat=float(match["shabbat"]),
            )
        except ValueError:      # למשל שעה כמו 25:99 שנוצרה משגיאת OCR
            return None
    return None


class TypeAParser(BaseParser):
    report_type = ReportType.TYPE_A

    def parse_rows(self, raw_text: str, dates: Sequence[date] | None) -> list[AttendanceRow]:
        rows: list[AttendanceRow] = []
        words_per_row: list[list[str]] = []

        for line in strip_direction_marks(raw_text).splitlines():
            row = parse_row(line)
            if row is not None:
                rows.append(row)
                words_per_row.append(_candidate_words(line))
            elif TIME_ANYWHERE.search(line) and len(DECIMAL.findall(line)) >= 3:
                # נראית כמו שורת נתונים אבל לא פוענחה - לא מדלגים בשקט
                logger.warning("שורה לא פוענחה: %r", line)

        location = _find_location(words_per_row)
        rows = [
            replace(row, location=_snap_location(words, location))
            for row, words in zip(rows, words_per_row)
        ]
        return _attach_dates(rows, dates)

    def build_summary(self, raw_text: str, rows: list[AttendanceRow]) -> ReportSummary:
        text = strip_direction_marks(raw_text)
        return replace(
            summarize_rows(rows),
            bonus=_find_labeled_number(text, "בונוס"),
            travel=_find_labeled_number(text, "נסיעות"),
        )

    def header_fields(self, raw_text: str) -> dict:
        for line in strip_direction_marks(raw_text).splitlines():
            if "הנשר" in line:
                return {"company_name": line.strip()}
        return {}


if __name__ == "__main__":
    # הרצה ידנית:  python -m attendance_report.parsing.type_a_parser output/a_r_9_raw.txt
    import sys
    from pathlib import Path

    report = TypeAParser().parse(Path(sys.argv[1]).read_text(encoding="utf-8"))
    for row in report.rows:
        print(row)
    print(report.summary)
