"""generation/pdf_export.py - ממיר קובץ HTML ל-PDF בעזרת Edge או Chrome (בלי התקנות).

הדפדפן רץ ברקע (headless) ומדפיס את הדף ל-PDF לפי ההגדרות של @page (A4),
בלי כותרות וכותרות תחתונות של הדפדפן.
"""
import os
import shutil
import subprocess
from pathlib import Path

from attendance_report.errors import RenderError

_WINDOWS_PATHS = (
    r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
    r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
    r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
)
_COMMANDS = ("msedge", "chrome", "google-chrome", "chromium", "chromium-browser")


def find_browser() -> str | None:
    for template in _WINDOWS_PATHS:
        path = os.path.expandvars(template)
        if os.path.exists(path):
            return path
    for command in _COMMANDS:
        found = shutil.which(command)
        if found:
            return found
    return None


def html_to_pdf(html_path: str | Path, pdf_path: str | Path, browser: str | None = None) -> Path:
    """מדפיס את קובץ ה-HTML ל-PDF. זורק שגיאה ברורה אם אין דפדפן מתאים."""
    browser = browser or find_browser()
    if browser is None:
        raise RenderError("לא נמצא Edge או Chrome. אפשר להדפיס את ה-HTML ל-PDF ידנית (Ctrl+P).")

    html_path = Path(html_path).resolve()
    pdf_path = Path(pdf_path).resolve()
    command = [
        browser,
        "--headless",
        "--disable-gpu",
        "--disable-dev-shm-usage",     # בקונטיינרים /dev/shm קטן
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() == 0:
        command.insert(2, "--no-sandbox")     # נדרש רק כשרצים כ-root בלינוקס

    try:
        subprocess.run(command, check=True, capture_output=True, timeout=60)
    except (subprocess.SubprocessError, OSError) as error:
        raise RenderError(f"הדפדפן נכשל ביצירת ה-PDF: {error}") from error
    if not pdf_path.exists():
        raise RenderError("הדפדפן לא יצר קובץ PDF")
    return pdf_path
