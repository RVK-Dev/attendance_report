"""parsing/table_cells.py - קריאת דו"ח סוג B תא אחרי תא, לפי קווי הטבלה.

למה לא OCR על כל העמוד? ב-B כל תא מוקף בקווים, ו-OCR רגיל מערבב תאים,
מאבד נקודות ונקודתיים ("307" במקום 3.07) וקורא "/1/" כאות. כאן:
  1. מזהים את קווי הטבלה ומוצאים את התאים (המלבנים שבין הקווים).
  2. מקבצים אותם לשורות, מימין לשמאל.
  3. קוראים כל תא לבד, עם רשימת תווים מותרת (ספרות, נקודה, נקודתיים, נטוי).

הפלט הוא טקסט בפורמט קבוע, שורה לכל שורה בטבלה, והפרסר של B קורא אותו:
    summary: ימי עבודה | שעות חודשיות | מחיר לשעה | סה"כ לתשלום
    row: תאריך | כניסה | יציאה | סה"כ שעות

הרצה ידנית:  python -m attendance_report.parsing.table_cells input_pdfs/n_r_5_n.pdf
דורש: pip install opencv-python-headless
"""
import sys
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from attendance_report.domain.numbers import clean_number
from attendance_report.parsing.ocr import count_pages, pdf_page_to_image, recognize
from attendance_report.parsing.preprocess import detect_lines

Box = tuple[int, int, int, int]      # x, y, רוחב, גובה

MIN_CELLS_IN_TABLE_ROW = 5           # שורת טבלה ראשית: תאריך, יום, כניסה, יציאה, סה"כ (והערות)
CELL_MARGIN = 8                      # פיקסלים שחותכים מכל צד, כדי שהקווים לא ייכנסו לקריאה
MIN_INK = 0.01                       # פחות מ-1% פיקסלים כהים = תא ריק

TIME_CELLS = "0123456789:"
DATE_CELLS = "0123456789/"
NUMBER_CELLS = "0123456789.,"


@dataclass(frozen=True)
class TypeBTable:
    summary: tuple[str, ...]                    # ימי עבודה, שעות, מחיר לשעה, סה"כ לתשלום
    rows: tuple[tuple[str, str, str, str], ...]  # תאריך, כניסה, יציאה, סה"כ שעות


# ---------- מציאת התאים ----------

def find_cells(gray: np.ndarray) -> list[Box]:
    """כל המלבנים שנסגרים בין קווי הטבלה, בגודל שמתאים לתא."""
    height, width = gray.shape
    lines = detect_lines(gray, dilation=5)      # עיבוי חזק יותר סוגר פערים קטנים בקווים
    contours, _ = cv2.findContours(cv2.bitwise_not(lines), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)

    boxes = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if width * 0.025 < w < width * 0.4 and height * 0.007 < h < height * 0.035:
            boxes.append((x, y, w, h))
    return boxes


def group_rows(boxes: list[Box]) -> list[list[Box]]:
    """מקבץ תאים לשורות (מלמעלה למטה). בכל שורה: מימין לשמאל, כמו בעברית."""
    if not boxes:
        return []
    boxes = sorted(boxes, key=lambda b: b[1] + b[3] / 2)
    tolerance = sorted(b[3] for b in boxes)[len(boxes) // 2] * 0.5   # חצי מגובה תא טיפוסי

    rows: list[list[Box]] = []
    current: list[Box] = []
    for box in boxes:
        center = box[1] + box[3] / 2
        if current and abs(center - np.mean([b[1] + b[3] / 2 for b in current])) > tolerance:
            rows.append(current)
            current = []
        current.append(box)
    rows.append(current)
    return [sorted(row, key=lambda b: -(b[0] + b[2] / 2)) for row in rows]


# ---------- קריאת תא ----------

def ocr_cell(gray: np.ndarray, box: Box, allowed: str) -> str:
    """קורא תא אחד. תא ריק מחזיר מחרוזת ריקה (בלי לתת ל-OCR להמציא תווים)."""
    x, y, w, h = box
    crop = gray[y + CELL_MARGIN:y + h - CELL_MARGIN, x + CELL_MARGIN:x + w - CELL_MARGIN]
    if crop.size == 0:
        return ""
    _, binary = cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if (binary == 0).mean() < MIN_INK:
        return ""
    binary = cv2.copyMakeBorder(binary, 12, 12, 12, 12, cv2.BORDER_CONSTANT, value=255)
    config = f"--psm 7 -c tessedit_char_whitelist={allowed}"
    text = recognize(binary, lang="eng", config=config).strip()
    return clean_number(text) if allowed == NUMBER_CELLS else text


# ---------- הטבלה כולה ----------

def read_type_b_table(image: Image.Image) -> TypeBTable:
    gray = np.array(image.convert("L"))
    width = gray.shape[1]
    rows = group_rows(find_cells(gray))

    first_table_row = next((i for i, row in enumerate(rows) if len(row) >= MIN_CELLS_IN_TABLE_ROW), None)
    if first_table_row is None:
        return TypeBTable(summary=(), rows=())

    # תיבת הסיכום שמעל הטבלה: הערכים בתא הצר שבצד שמאל (כשמאל = סוף השורה ברשימה)
    summary = tuple(
        ocr_cell(gray, row[-1], NUMBER_CELLS)
        for row in rows[:first_table_row]
        if 0.08 * width <= row[-1][2] <= 0.11 * width
    )

    # הטבלה: השורה הראשונה היא שורת כותרות. בכל שורה מימין לשמאל:
    # תאריך, יום, כניסה, יציאה, סה"כ שעות, (הערות)
    table_rows = [row for row in rows[first_table_row:] if len(row) >= MIN_CELLS_IN_TABLE_ROW][1:]
    data = tuple(
        (
            ocr_cell(gray, row[0], DATE_CELLS),
            ocr_cell(gray, row[2], TIME_CELLS),
            ocr_cell(gray, row[3], TIME_CELLS),
            ocr_cell(gray, row[4], NUMBER_CELLS),
        )
        for row in table_rows
    )
    return TypeBTable(summary=summary, rows=data)


def to_text(table: TypeBTable) -> str:
    """הפורמט הקבוע שהפרסר של B קורא."""
    lines = ["summary: " + " | ".join(table.summary)]
    lines += ["row: " + " | ".join(row) for row in table.rows]
    return "\n".join(lines) + "\n"


def ocr_pdf_cells(pdf_path: str | Path) -> str:
    """PDF מסוג B -> טקסט בפורמט הקבוע (כל העמודים, לפי הסדר)."""
    pdf_path = Path(pdf_path)
    parts = [
        to_text(read_type_b_table(pdf_page_to_image(pdf_path, i)))
        for i in range(count_pages(pdf_path))
    ]
    return "".join(parts)


if __name__ == "__main__":
    pdf_path = Path(sys.argv[1])
    text = ocr_pdf_cells(pdf_path)

    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / f"{pdf_path.stem}_cells.txt"
    out_file.write_text(text, encoding="utf-8")
    print(f"נשמר ב: {out_file}")
