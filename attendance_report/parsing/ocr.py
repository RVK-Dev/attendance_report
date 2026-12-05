"""parsing/ocr.py - שלב 1: OCR בעברית. מקובץ PDF סרוק למחרוזת טקסט גולמית.

כניסה: נתיב לקובץ PDF.  יציאה: מחרוזת גולמית (בלי ניקוי ובלי פרסור).

איפה Tesseract? לפי הסדר: משתנה הסביבה TESSERACT_CMD, ואחרת מה שנמצא ב-PATH
(Docker, לינוקס, מק), ואחרת מקום ההתקנה הרגיל ב-Windows.
"""
import io
import os
import shutil
import sys
from pathlib import Path

try:
    import pymupdf as fitz      # השם החדש של PyMuPDF
except ImportError:
    import fitz                   # גרסאות ישנות
import pytesseract
from PIL import Image

from attendance_report.config import OCR_DPI

LANG = "heb"
PSM = 6            # "בלוק אחיד של טקסט" - מתאים לטבלאות

_WINDOWS_TESSERACT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def configure_tesseract() -> None:
    explicit = os.environ.get("TESSERACT_CMD")
    if explicit:
        pytesseract.pytesseract.tesseract_cmd = explicit
    elif shutil.which("tesseract") is None and _WINDOWS_TESSERACT.exists():
        pytesseract.pytesseract.tesseract_cmd = str(_WINDOWS_TESSERACT)


configure_tesseract()


def pdf_page_to_image(pdf_path: Path, page_number: int = 0, dpi: int = OCR_DPI) -> Image.Image:
    """ממיר עמוד אחד מה-PDF לתמונה."""
    with fitz.open(pdf_path) as doc:
        page = doc[page_number]
        pix = page.get_pixmap(dpi=dpi)
        return Image.open(io.BytesIO(pix.tobytes("png")))


def count_pages(pdf_path: str | Path) -> int:
    with fitz.open(pdf_path) as doc:
        return len(doc)


# שתי הפונקציות הבאות הן המקום היחיד בפרויקט שמכיר את מנוע ה-OCR.
# מודולים אחרים קוראים להן, וכך אפשר להחליף מנוע במקום אחד.

def recognize(image, lang: str, config: str = "") -> str:
    """OCR על תמונה (PIL או מערך numpy) -> טקסט."""
    return pytesseract.image_to_string(image, lang=lang, config=config)


def recognize_data(image, lang: str, config: str = "") -> dict:
    """OCR על תמונה -> מילון עם טקסט ומיקום של כל מילה (text, left, top, ...)."""
    return pytesseract.image_to_data(
        image, lang=lang, config=config, output_type=pytesseract.Output.DICT
    )


def image_to_text(image: Image.Image, lang: str = LANG, psm: int = PSM) -> str:
    """מריץ OCR על תמונה ומחזיר את הטקסט הגולמי."""
    return recognize(image, lang=lang, config=f"--psm {psm}")


def ocr_pdf(pdf_path: str | Path) -> str:
    """כל העמודים של ה-PDF -> מחרוזת אחת."""
    pdf_path = Path(pdf_path)
    pages = [image_to_text(pdf_page_to_image(pdf_path, i)) for i in range(count_pages(pdf_path))]
    return "\n".join(pages)


if __name__ == "__main__":
    # הרצה ידנית:  python -m attendance_report.parsing.ocr input_pdfs/a_r_9.pdf
    pdf_path = Path(sys.argv[1])
    text = ocr_pdf(pdf_path)

    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / f"{pdf_path.stem}_raw.txt"
    out_file.write_text(text, encoding="utf-8")
    print(f"נשמר ב: {out_file}")
