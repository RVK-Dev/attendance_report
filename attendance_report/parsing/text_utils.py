"""parsing/text_utils.py - ניקוי וזיהוי בסיסי בטקסט ש-OCR קרא. משותף לזיהוי ולפרסרים."""
import re

# סימני כיוון נסתרים ש-Tesseract מוסיף (מוצגים בעורך כ-RLM ו-LRM)
DIRECTION_MARKS = ("\u200e", "\u200f")

# מספר עשרוני כמו 6.50 או 3.07
DECIMAL = re.compile(r"\d+\.\d{2}")


def strip_direction_marks(text: str) -> str:
    for mark in DIRECTION_MARKS:
        text = text.replace(mark, "")
    return text
