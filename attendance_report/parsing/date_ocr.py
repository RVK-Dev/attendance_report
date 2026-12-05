"""parsing/date_ocr.py - קריאת עמודת התאריכים ישירות מהתמונה.

הסיבה: OCR בעברית משבש תאריכים (82, 882...), אבל OCR באנגלית קורא ספרות
ונטויות בצורה נקייה. מריצים אותו על כל העמוד ושומרים רק מילים שנראות כמו
dd/mm/yyyy, בסדר מלמעלה למטה (לפי המיקום האנכי בתמונה).
"""
import re
from datetime import date
from pathlib import Path

from PIL import Image

from attendance_report.parsing.ocr import count_pages, pdf_page_to_image, recognize_data

DATE_PATTERN = re.compile(r"(\d{2})/(\d{2})/(\d{4})")


def dates_from_image(image: Image.Image) -> list[date]:
    """כל התאריכים המלאים שבתמונה, מלמעלה למטה."""
    data = recognize_data(image.convert("L"), lang="eng", config="--psm 6")
    found = []
    for text, top in zip(data["text"], data["top"]):
        match = DATE_PATTERN.fullmatch(text.strip())
        if match is None:
            continue
        day, month, year = (int(part) for part in match.groups())
        try:
            found.append((top, date(year, month, day)))
        except ValueError:
            continue          # למשל 31/02 שנוצר משגיאת OCR
    found.sort(key=lambda item: item[0])
    return [value for _, value in found]


def ocr_dates(pdf_path: str | Path) -> list[date]:
    """כל התאריכים בכל עמודי ה-PDF, לפי הסדר."""
    pdf_path = Path(pdf_path)
    dates: list[date] = []
    for page_number in range(count_pages(pdf_path)):
        dates += dates_from_image(pdf_page_to_image(pdf_path, page_number))
    return dates
