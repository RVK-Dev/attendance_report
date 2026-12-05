"""parsing/type_b_parser.py - מטקסט הטבלה של דו"ח סוג B ל-AttendanceReport.

הקלט הוא הטקסט שמחזיר table_cells.py (שורה לכל שורה בטבלה):
    summary: ימי עבודה | שעות חודשיות | מחיר לשעה | סה"כ לתשלום
    row: תאריך | כניסה | יציאה | סה"כ שעות

מה שלמדנו מה-OCR של B:
  * שעות וסכומים נקראים בערך נכון, עם טעויות בודדות (3:06 במקום 8:06, 110 במקום 11:10).
    התיקון נעשה לפי הכלל "סה"כ = יציאה פחות כניסה": בוחרים את הערכים שמקיימים אותו
    בעלות הקטנה ביותר של שינוי בתווים.
  * התאריך נקרא רע (הנטוי הופך לספרה: 119122 במקום 1/9/22). אבל בדו"ח כל ימי החודש
    מופיעים ברצף, ולכן מחפשים את תאריך ההתחלה שמתאים להכי הרבה שורות,
    והתאריך של כל שורה הוא ההתחלה ועוד מספר השורה.
  * שורות ריקות (שישי, שבת, חג) מלאות רעש בתאים האפורים. שורה נחשבת יום עבודה רק
    אם לפחות שניים מהשדות שלה (כניסה, יציאה, סה"כ) נראים כמו ערך אמיתי.
"""
import logging
import re
import statistics
from collections.abc import Sequence
from datetime import date, timedelta
from itertools import product

from attendance_report.config import TYPE_B_CONSISTENCY_TOLERANCE_MINUTES, TYPE_B_PRIOR_PENALTY_PER_HOUR
from attendance_report.domain.calendar_he import hebrew_weekday
from attendance_report.domain.models import AttendanceRow, ReportSummary, ReportType
from attendance_report.domain.numbers import clean_number
from attendance_report.domain.timeutil import format_minutes, parse_clock, time_from_minutes
from attendance_report.parsing.parser_base import BaseParser

logger = logging.getLogger(__name__)

TOTAL_PATTERN = re.compile(r"\d{1,2}\.\d{2}")

# ספרות ש-OCR נוטה להחליף ביניהן
CONFUSABLE_GROUPS = ({"0", "6", "8"}, {"3", "8"}, {"5", "6"}, {"1", "7"}, {"4", "9"})

YEARS = range(2000, 2100)


# ---------- מרחק בין מחרוזות ----------

def _substitution_cost(a: str, b: str) -> float:
    if a == b:
        return 0.0
    if any(a in group and b in group for group in CONFUSABLE_GROUPS):
        return 0.5
    return 1.0


def _distance(a: str, b: str) -> float:
    """מרחק עריכה, כשהחלפה בין ספרות דומות זולה יותר."""
    previous = [float(j) for j in range(len(b) + 1)]
    for i, char_a in enumerate(a, start=1):
        current = [float(i)]
        for j, char_b in enumerate(b, start=1):
            current.append(min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + _substitution_cost(char_a, char_b),
            ))
        previous = current
    return previous[-1]


# ---------- מועמדים לכל שדה ----------

def _format_hours(hours: float) -> str:
    return f"{hours:.2f}"


def _single_substitutions(token: str) -> set[str]:
    variants = {token}
    for index, char in enumerate(token):
        for group in CONFUSABLE_GROUPS:
            if char in group:
                for other in group - {char}:
                    variants.add(token[:index] + other + token[index + 1:])
    return variants


def _time_candidates(token: str) -> dict[int, float]:
    """דקות מתחילת היום -> עלות, לכל פירוש סביר של התו שנקרא."""
    if not token:
        return {}
    variants = _single_substitutions(token)
    for variant in list(variants):
        if ":" not in variant and variant.isdigit() and 3 <= len(variant) <= 4:
            variants.add(variant[:-2] + ":" + variant[-2:])      # 801 -> 8:01

    candidates: dict[int, float] = {}
    for variant in variants:
        value = parse_clock(variant)
        if value is not None:
            candidates[value] = min(candidates.get(value, 99.0), _distance(token, variant))
    return candidates


def _total_candidates(token: str) -> dict[float, float]:
    """שעות (עשרוני) -> עלות."""
    if not token:
        return {}
    variants = _single_substitutions(token)
    for variant in list(variants):
        if variant.isdigit() and len(variant) == 3:
            variants.add(variant[0] + "." + variant[1:])          # 307 -> 3.07

    candidates: dict[float, float] = {}
    for variant in variants:
        if TOTAL_PATTERN.fullmatch(variant):
            value = float(variant)
            candidates[value] = min(candidates.get(value, 99.0), _distance(token, variant))
    return candidates


# ---------- תיקון שורה ----------

def _consistent(entry: int, exit_: int, total: float) -> bool:
    return exit_ > entry and abs((exit_ - entry) - total * 60) <= TYPE_B_CONSISTENCY_TOLERANCE_MINUTES


def _prior_penalty(entry: int, exit_: int, prior: tuple[float, float] | None) -> float:
    if prior is None:
        return 0.0
    return TYPE_B_PRIOR_PENALTY_PER_HOUR * (abs(entry - prior[0]) + abs(exit_ - prior[1])) / 60


def _resolve(tokens: tuple[str, str, str], prior) -> tuple[int, int, float] | None:
    """הכניסה, היציאה והסה"כ (בעלות הקטנה ביותר) שמקיימים יציאה-כניסה=סה"כ."""
    entry_token, exit_token, total_token = tokens
    entries = _time_candidates(entry_token)
    exits = _time_candidates(exit_token)
    totals = _total_candidates(total_token)

    best: tuple[float, tuple[int, int, float]] | None = None

    def consider(entry, exit_, total, cost):
        nonlocal best
        cost += _prior_penalty(entry, exit_, prior)
        if best is None or cost < best[0]:
            best = (cost, (entry, exit_, total))

    for (entry, entry_cost), (exit_, exit_cost), (total, total_cost) in product(
        entries.items(), exits.items(), totals.items()
    ):
        if _consistent(entry, exit_, total):
            consider(entry, exit_, total, entry_cost + exit_cost + total_cost)

    for (entry, entry_cost), (exit_, exit_cost) in product(entries.items(), exits.items()):
        if exit_ > entry:                                           # סה"כ חסר או שבור
            total = round((exit_ - entry) / 60, 2)
            consider(entry, exit_, total, entry_cost + exit_cost + _distance(total_token, _format_hours(total)))

    for (entry, entry_cost), (total, total_cost) in product(entries.items(), totals.items()):
        exit_ = entry + round(total * 60)                           # יציאה חסרה או שבורה
        if exit_ < 24 * 60:
            consider(entry, exit_, total, entry_cost + total_cost + _distance(exit_token, format_minutes(exit_)))

    for (exit_, exit_cost), (total, total_cost) in product(exits.items(), totals.items()):
        entry = exit_ - round(total * 60)                           # כניסה חסרה או שבורה
        if entry >= 0:
            consider(entry, exit_, total, exit_cost + total_cost + _distance(entry_token, format_minutes(entry)))

    return None if best is None else best[1]


def _looks_like_work_day(tokens: tuple[str, str, str]) -> bool:
    """לפחות שניים משלושת השדות נראים כמו ערך אמיתי (ולא רעש מתא אפור)."""
    entry_token, exit_token, total_token = tokens
    real_fields = sum([
        bool(_time_candidates(entry_token)),
        bool(_time_candidates(exit_token)),
        bool(_total_candidates(total_token)),
    ])
    return real_fields >= 2


def _typical_times(rows: list[tuple[str, str, str]]) -> tuple[float, float] | None:
    """כניסה ויציאה חציוניות, מתוך שורות שנקראו נכון ומקיימות את הכלל כמו שהן."""
    entries, exits = [], []
    for entry_token, exit_token, total_token in rows:
        entry_min, exit_min = parse_clock(entry_token), parse_clock(exit_token)
        if entry_min is not None and exit_min is not None and TOTAL_PATTERN.fullmatch(total_token):
            if _consistent(entry_min, exit_min, float(total_token)):
                entries.append(entry_min)
                exits.append(exit_min)
    if len(entries) < 3:
        return None
    return statistics.median(entries), statistics.median(exits)


# ---------- תאריכים ----------

def _date_matches(token: str, value: date) -> bool:
    """התאריך המצופה מופיע בתו, גם אם ה-OCR הוסיף ספרות במקום הנטוי."""
    digits = "".join(ch for ch in token if ch.isdigit())
    day, month, year = str(value.day), str(value.month), f"{value.year % 100:02d}"
    if not (digits.startswith(day) and digits.endswith(year)):
        return False
    middle = digits[len(day):len(digits) - 2]
    position = 0
    for char in month:                      # החודש מופיע באמצע (כתת-סדרה)
        position = middle.find(char, position)
        if position < 0:
            return False
        position += 1
    return True


def _exact_match(token: str, value: date) -> bool:
    return token.strip() == f"{value.day}/{value.month}/{value.year % 100:02d}"


def _find_start_date(date_tokens: list[str]) -> date | None:
    """תאריך ההתחלה (ה-1 בחודש) שמתאים להכי הרבה שורות. None אם אין התאמה משכנעת."""
    best_key, best_start = None, None
    for year in YEARS:
        for month in range(1, 13):
            start = date(year, month, 1)
            loose = exact = 0
            for index, token in enumerate(date_tokens):
                value = start + timedelta(days=index)
                loose += _date_matches(token, value)
                exact += _exact_match(token, value)
            key = (loose, exact)
            if best_key is None or key > best_key:
                best_key, best_start = key, start
    non_empty = sum(1 for token in date_tokens if token)
    if best_key is None or best_key[0] < max(3, non_empty // 2):
        return None
    return best_start


# ---------- הפרסר ----------

def _split(line: str, prefix: str, count: int) -> list[str]:
    parts = [part.strip() for part in line[len(prefix):].split("|")]
    return (parts + [""] * count)[:count]


def _to_number(token: str) -> float | None:
    try:
        return float(clean_number(token))
    except ValueError:
        return None


def _read_tokens(raw_text: str) -> tuple[list[str], list[list[str]]]:
    """הטקסט של table_cells -> (תווי הסיכום, תווי כל שורה)."""
    summary_tokens: list[str] = []
    row_tokens: list[list[str]] = []
    for line in raw_text.splitlines():
        line = line.strip()
        if line.startswith("summary:"):
            summary_tokens = _split(line, "summary:", 4)
        elif line.startswith("row:"):
            row_tokens.append(_split(line, "row:", 4))
    return summary_tokens, row_tokens


class TypeBParser(BaseParser):
    report_type = ReportType.TYPE_B

    def parse_rows(self, raw_text: str, dates: Sequence[date] | None) -> list[AttendanceRow]:
        # dates לא בשימוש: ב-B התאריכים משוחזרים מהרצף
        _, row_tokens = _read_tokens(raw_text)

        start = _find_start_date([tokens[0] for tokens in row_tokens])
        if start is None:
            logger.warning("לא נמצא תאריך התחלה שמתאים לשורות - התאריכים לא הוצמדו")

        measurements = [(t[1], t[2], t[3]) for t in row_tokens]
        prior = _typical_times([m for m in measurements if _looks_like_work_day(m)])

        rows: list[AttendanceRow] = []
        for index, tokens in enumerate(measurements):
            value = None if start is None else start + timedelta(days=index)
            weekday = None if value is None else hebrew_weekday(value)

            entry = exit_ = total = None
            if _looks_like_work_day(tokens):
                resolved = _resolve(tokens, prior)
                if resolved is None:
                    logger.warning("שורה %d לא תוקנה: %r", index + 1, tokens)
                else:
                    entry_min, exit_min, total = resolved
                    entry, exit_ = time_from_minutes(entry_min), time_from_minutes(exit_min)

            rows.append(AttendanceRow(
                date=value, weekday=weekday, entry=entry, exit=exit_, total_hours=total,
            ))
        return rows

    def build_summary(self, raw_text: str, rows: list[AttendanceRow]) -> ReportSummary:
        summary_tokens, _ = _read_tokens(raw_text)
        worked = [row for row in rows if row.total_hours is not None]
        days, hours, rate, pay = (_to_number(token) for token in (summary_tokens + [""] * 4)[:4])

        # אם הסיכום לא נקרא, מחשבים מהשורות
        return ReportSummary(
            work_days=int(days) if days is not None else len(worked),
            total_hours=hours if hours is not None else round(sum(row.total_hours for row in worked), 2),
            hourly_rate=rate,
            total_pay=pay,
        )
