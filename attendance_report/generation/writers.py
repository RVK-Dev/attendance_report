"""generation/writers.py - כותבי קבצי פלט, לפי פורמט.

כל כותב מקבל את ה-HTML ונתיב בלי סיומת, וכותב קובץ (או קבצים) ומחזיר את הנתיב
של הפלט הסופי. כדי להוסיף פורמט חדש כותבים פונקציה ומוסיפים שורה ל-WRITERS.
הפורמטים הזמינים ב-CLI נלקחים ממילון זה.
"""
from collections.abc import Callable
from pathlib import Path

from attendance_report.generation.pdf_export import html_to_pdf

Writer = Callable[[str, Path], Path]


def write_html(html: str, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    # לא with_suffix: שם קובץ עם נקודה ("scan.2022") היה נחתך
    target = destination.parent / f"{destination.name}.html"
    target.write_text(html, encoding="utf-8")
    return target


def write_pdf(html: str, destination: Path) -> Path:
    """כותב HTML כקובץ ביניים, וממיר אותו ל-PDF. זורק RenderError אם ההמרה נכשלה."""
    html_file = write_html(html, destination)
    return html_to_pdf(html_file, html_file.with_suffix(".pdf"))


WRITERS: dict[str, Writer] = {
    "html": write_html,
    "pdf": write_pdf,
}
