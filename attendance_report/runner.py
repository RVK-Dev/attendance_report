"""attendance_report/runner.py - מעבד קובץ PDF אחד:
קריאה -> בדיקה -> שינוי -> בדיקה -> גנרוט -> כתיבה.

המתזמר מקבל את כל החלקים מבחוץ (reader, transform_report, render), ולא יוצר שום
אובייקט בעצמו. כך אפשר להחליף כל חלק, ובטסטים משתמשים בקורא מזויף בלי OCR.
קובץ המקור לא משתנה אף פעם: הפלט נכתב תמיד לקובץ חדש.
אותו קובץ ואותו seed נותנים תמיד אותו פלט. seed אחר נותן וריאציה אחרת.
"""
import logging
from collections.abc import Callable
from pathlib import Path

from attendance_report.domain.invariants import check_report
from attendance_report.domain.models import AttendanceReport
from attendance_report.errors import InvariantError, RenderError
from attendance_report.generation.writers import WRITERS

logger = logging.getLogger(__name__)

Reader = Callable[[Path], AttendanceReport]
Transform = Callable[[AttendanceReport, int], AttendanceReport]
Render = Callable[[AttendanceReport], str]


def process_pdf(
    pdf_path: str | Path,
    output_dir: str | Path,
    seed: int,
    output_format: str,
    *,
    reader: Reader,
    transform_report: Transform,
    render: Render,
) -> Path:
    """מחזירה את הנתיב של הקובץ שנוצר (בפורמט המבוקש, או HTML אם אי אפשר ליצור PDF)."""
    pdf_path = Path(pdf_path)
    report = reader(pdf_path)

    for problem in check_report(report):
        # הפרה בדו"ח המקורי = כנראה שגיאת OCR שלא נתפסה
        logger.warning("%s, במקור: %s", pdf_path.name, problem)

    new_report = transform_report(report, seed)
    problems = check_report(new_report)
    if problems:
        raise InvariantError("הדו\"ח אחרי השינוי אינו תקין:\n" + "\n".join(problems))

    html = render(new_report)
    destination = Path(output_dir) / f"{pdf_path.stem}_v{seed}"
    try:
        return WRITERS[output_format](html, destination)
    except RenderError as error:
        logger.warning("לא נוצר %s: %s. נשמר HTML במקום.", output_format, error)
        return WRITERS["html"](html, destination)
