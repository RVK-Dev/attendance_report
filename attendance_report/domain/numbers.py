"""domain/numbers.py - ניקוי מספרים שנקראו ב-OCR."""


def clean_number(text: str) -> str:
    """משאיר ספרות ונקודה עשרונית אחת (האחרונה).

    '2,.574.60' -> '2574.60',  '2,574.60' -> '2574.60',  '84.00' -> '84.00'
    """
    kept = "".join(ch for ch in text if ch.isdigit() or ch == ".")
    head, dot, tail = kept.rpartition(".")
    if not dot:
        return kept
    return head.replace(".", "") + "." + tail
