"""generation/html_renderer.py - מ-AttendanceReport ל-HTML.

המעטפת (html, head, כיתוב תחתון) משותפת לכל הסוגים. את גוף הדף בונה "פריסה"
לפי סוג הדו"ח (LAYOUTS). כדי לתמוך בסוג חדש מוסיפים פריסה ושורה אחת במילון.

המחלקה מכירה רק את אובייקט הדו"ח: שום דבר על OCR או על פרסור.
כדי לקבל PDF מדפיסים את הדף מהדפדפן, או משתמשים ב-pdf_export.py.
"""
from html import escape

from attendance_report.domain.models import AttendanceReport, ReportType
from attendance_report.generation.type_a_layout import TypeALayout
from attendance_report.generation.type_b_layout import TypeBLayout

LAYOUTS = {
    ReportType.TYPE_A: TypeALayout(),
    ReportType.TYPE_B: TypeBLayout(),
}


class HtmlRenderer:
    def __init__(self, footer: str | None = None):
        """footer: כיתוב קטן בתחתית הדף (למשל כדי לסמן שהדו"ח הוא וריאציה מחוללת)."""
        self.footer = footer

    def render(self, report: AttendanceReport) -> str:
        """מחזיר מחרוזת HTML שלמה."""
        layout = LAYOUTS[report.report_type]
        footer = f'<p class="footer">{escape(self.footer)}</p>\n' if self.footer else ""
        return (
            '<!DOCTYPE html>\n'
            '<html dir="rtl" lang="he">\n'
            '<head>\n'
            '<meta charset="utf-8">\n'
            f'<title>{layout.title(report)}</title>\n'
            f'<style>{layout.style}</style>\n'
            '</head>\n'
            '<body>\n'
            f'{layout.body(report)}'
            f'{footer}'
            '</body>\n'
            '</html>\n'
        )
