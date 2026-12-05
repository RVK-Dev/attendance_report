"""parsing/preprocess.py - זיהוי קווי הטבלה בתמונה.

בדו"חות מסוג B קווי הטבלה נקראים ב-OCR כתווים (| = [) ומשבשים את המספרים.
מזהים קווים אופקיים ואנכיים ארוכים, ואז table_cells.py קורא כל תא שבין הקווים.
דורש: pip install opencv-python-headless
"""
import cv2
import numpy as np

# קו נחשב "ארוך" אם הוא לפחות 1/30 מרוחב העמוד (אופקי) או 1/60 מגובהו (אנכי).
# אותיות וספרות קצרות בהרבה, ולכן לא נמחקות.
HORIZONTAL_FRACTION = 30
VERTICAL_FRACTION = 60


def detect_lines(gray: np.ndarray, dilation: int = 3) -> np.ndarray:
    """מסכה (255 = קו) של קווים אופקיים ואנכיים ארוכים בתמונה בגווני אפור."""
    # שחור-לבן מקומי (מתמודד עם רקע לא אחיד וכתמי סריקה). טקסט וקווים = לבן
    binary = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 15
    )

    height, width = binary.shape
    horizontal = cv2.morphologyEx(
        binary, cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (max(width // HORIZONTAL_FRACTION, 1), 1)),
    )
    vertical = cv2.morphologyEx(
        binary, cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(height // VERTICAL_FRACTION, 1))),
    )

    # מעבים מעט את הקווים כדי שלא יישארו שוליים דקים
    return cv2.dilate(cv2.bitwise_or(horizontal, vertical), np.ones((dilation, dilation), np.uint8))
