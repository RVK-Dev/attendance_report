"""attendance_report/config.py - כל המספרים והספים של הפרויקט במקום אחד.

כדי לשנות כלל (טווח הזזה, סף זיהוי, רגישות תיקון) משנים שורה אחת בקובץ הזה.
"""
from dataclasses import dataclass

# ---------- OCR ----------
OCR_DPI = 300                               # רזולוציית ההמרה מ-PDF לתמונה

# ---------- זיהוי סוג הדו"ח ----------
CLASSIFIER_MIN_LINES = 5                    # כמה שורות מתאימות צריך כדי שסימן מבני ייחשב

# ---------- פרסר סוג A ----------
LOCATION_MIN_ROWS = 3                       # כמה שורות צריכות לחזור על מילה כדי שתיחשב מקום עבודה
LOCATION_MIN_SIMILARITY = 0.6               # עד כמה מילה משובשת צריכה להידמות למקום כדי לקבל אותו

# ---------- פרסר סוג B ----------
TYPE_B_CONSISTENCY_TOLERANCE_MINUTES = 0.7  # סה"כ מעוגל לשתי ספרות = 0.6 דקות
TYPE_B_PRIOR_PENALTY_PER_HOUR = 0.5         # עלות על כניסה/יציאה רחוקות מהרגיל בדו"ח

# ---------- בדיקות הגיון ----------
HOURS_TOLERANCE = 0.01                      # הפרש מותר בשעות (עיגול)


# ---------- כללי השינוי ----------
@dataclass(frozen=True)
class TransformRules:
    remove_shabbat: bool = True               # בלי שבת בכלל
    max_shift_minutes: int = 30               # הזזת כניסה ויציאה עד +-30 דקות
    shift_step_minutes: int = 5               # בקפיצות של 5 דקות
    length_change_probability: float = 0.3    # הסיכוי לשנות אורך יום בשורה
    length_deltas: tuple[int, ...] = (-30, -15, 15, 30)


NO_CHANGES = TransformRules(
    remove_shabbat=False, max_shift_minutes=0, length_change_probability=0.0
)
