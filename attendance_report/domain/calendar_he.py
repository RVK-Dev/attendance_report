"""domain/calendar_he.py - שמות ימי השבוע בעברית לפי תאריך."""
from datetime import date

# לפי date.weekday(): שני=0 ... ראשון=6
_NAMES_BY_PYTHON_WEEKDAY = ("שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון")

SATURDAY_PYTHON_WEEKDAY = 5


def hebrew_weekday(value: date) -> str:
    """02/10/2022 -> 'ראשון'."""
    return _NAMES_BY_PYTHON_WEEKDAY[value.weekday()]


_MONTHS_SHORT = ("ינו", "פבר", "מרץ", "אפר", "מאי", "יונ", "יול", "אוג", "ספט", "אוק", "נוב", "דצמ")


def period_label(value: date) -> str:
    """2022-09-01 -> 'ספט-22' (כמו הכותרת "כרטיס עובד לחודש" בדו"ח B)."""
    return f"{_MONTHS_SHORT[value.month - 1]}-{value.year % 100:02d}"
