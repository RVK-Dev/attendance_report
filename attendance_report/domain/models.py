"""domain/models.py - החוזה של הפרויקט.

מכאן והלאה אף אחד לא יודע מאיזה PDF הגענו: כולם מכירים רק AttendanceReport.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time, timedelta
from enum import Enum


class ReportType(Enum):
    TYPE_A = "TYPE_A"   # עמודות: מקום עבודה, הפסקה, 100%/125%/150%/שבת
    TYPE_B = "TYPE_B"   # כרטיס עובד: הערות, מחיר לשעה, סה"כ לתשלום


@dataclass(frozen=True)
class AttendanceRow:
    """שורה אחת בדו"ח (יום אחד). אי אפשר לשנות אותה אחרי היצירה."""

    # --- שדות משותפים לשני הסוגים ---
    date: date | None
    weekday: str  | None                    # "יום ראשון" / "ראשון"
    entry: time | None                # None = יום בלי נוכחות (שישי/שבת ריקים)
    exit: time | None
    total_hours: float | None

    # --- רק בסוג A (בסוג B נשארים None) ---
    location: str | None = None
    break_duration: timedelta | None = None   # משך ההפסקה (00:30), לא שעה על השעון
    hours_100: float | None = None
    hours_125: float | None = None
    hours_150: float | None = None
    hours_shabbat: float | None = None

    # --- רק בסוג B ---
    notes: str | None = None          # למשל "ערב ראש השנה"


@dataclass(frozen=True)
class ReportSummary:
    """שורת הסיכום של הדו"ח."""

    # --- משותף ---
    work_days: int
    total_hours: float

    # --- רק בסוג A ---
    total_break: timedelta | None = None
    total_100: float | None = None
    total_125: float | None = None
    total_150: float | None = None
    total_shabbat: float | None = None
    bonus: float | None = None
    travel: float | None = None

    # --- רק בסוג B ---
    hourly_rate: float | None = None
    total_pay: float | None = None


@dataclass(frozen=True)
class AttendanceReport:
    """דו"ח נוכחות שלם. זה האובייקט היחיד שעובר בין הפרסור, השינוי והגנרוט."""

    report_type: ReportType
    rows: tuple[AttendanceRow, ...]   # tuple ולא list, כדי שגם הרשימה לא תשתנה
    summary: ReportSummary
    company_name: str | None = None   # סוג A: כותרת החברה
    employee_name: str | None = None  # סוג B
    period_label: str | None = None   # סוג B: "ספט-22"




"""
from dataclasses import dataclass
from datetime import date,time

class day_of_workind_kind_B:
    date: date
    day: str
    Entry_Time: time
    exit_Time: time
    Total_Hours: float
    Notes: str

class day_of_workind_kind_A:
    date: date
    day: str
    location: str
    Entry_Time: time
    exit_Time: time
    break_time: time
    Total_Hours: float
    percent_100:float
    percent_125:float
    percent_150:float
    shabat: float

@dataclass(frozen=True)
class B:
    name: str
    days_Of_Working_Per_Manth : int
    Total_Monthly_Hours: float
    Price_Per_Hour: float
    TotalAmount: float
    Manth: str
    WorkerCard: list[day_of_workind_kind_B]

@dataclass(frozen=True)
class A:
   header: str
   WorkerCard: list[day_of_workind_kind_A]
   days: int
   Total_Monthly_Hours: float
   total_percent_100: float
   total_percent_125: float
   total_percent_150: float
   total_shabat: float
   Bonus:float
   Travel:float
   """








