"""attendance_report/errors.py - היררכיית שגיאות קטנה.

כל שגיאה שהפרויקט זורק בכוונה יורשת מ-AttendanceError, וכך ה-CLI יכול לתפוס אותן
ולהדפיס הודעה קצרה. שגיאה אחרת היא באג, ומקבלת traceback עם -v.
השגיאות יורשות גם מ-ValueError או RuntimeError, כדי שקוד ישן שתופס אותן ימשיך לעבוד.
"""


class AttendanceError(Exception):
    """השורש של כל השגיאות של הפרויקט."""


class ClassificationError(AttendanceError, ValueError):
    """לא הצלחנו להחליט איזה סוג דו"ח זה."""


class ParseError(AttendanceError, ValueError):
    """הטקסט שה-OCR קרא לא הפך לדו"ח (למשל, לא נמצאה אף שורת נתונים)."""


class InvariantError(AttendanceError, ValueError):
    """דו"ח שנוצר מפר כלל הגיון (למשל אחרי שינוי)."""


class RenderError(AttendanceError, RuntimeError):
    """יצירת קובץ הפלט (HTML או PDF) נכשלה."""
