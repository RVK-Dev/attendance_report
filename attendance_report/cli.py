"""attendance_report/cli.py - שורת הפקודה, והמקום שבו מרכיבים את החלקים (reader, transform, render).

    attendance-report input_pdfs/report.pdf -o output/
    attendance-report input_pdfs/*.pdf --format html -o output/
    attendance-report report.pdf --seed 5 -v
"""
import argparse
import glob
import logging
import sys
from pathlib import Path

from attendance_report.errors import AttendanceError
from attendance_report.generation.html_renderer import HtmlRenderer
from attendance_report.generation.writers import WRITERS
from attendance_report.runner import Reader, process_pdf
from attendance_report.transformation.transformer import transform

logger = logging.getLogger("attendance_report")


def read_with_ocr(pdf_path: Path):
    # ייבוא כאן, כדי ש---help ובדיקות של שאר המערכת לא ידרשו OCR מותקן
    from attendance_report.parsing.pipeline import read_report
    return read_report(pdf_path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="attendance-report",
        description="מייצר וריאציה הגיונית של דו\"ח נוכחות סרוק (PDF), עם אותו מבנה ועיצוב.",
    )
    parser.add_argument("pdfs", nargs="+", help="קובצי PDF (אפשר תבנית כמו input_pdfs/*.pdf)")
    parser.add_argument("-o", "--output", type=Path, default=Path("output"), help="תיקיית הפלט (ברירת מחדל: output)")
    parser.add_argument("--format", choices=sorted(WRITERS), default="pdf", help="פורמט הפלט (ברירת מחדל: pdf)")
    parser.add_argument("--html-only", action="store_true", help="קיצור ל---format html")
    parser.add_argument("--seed", type=int, default=0, help="קובע את הווריאציה. אותו seed נותן אותו פלט (ברירת מחדל: 0)")
    parser.add_argument("-v", "--verbose", action="store_true", help="הדפסת פרטים נוספים (וגם traceback מלא בשגיאה לא צפויה)")
    return parser


def expand_inputs(patterns: list[str]) -> list[Path]:
    """ב-Windows (PowerShell) המעטפת לא מרחיבה *, ולכן עושים את זה כאן."""
    paths: list[Path] = []
    for pattern in patterns:
        if any(char in pattern for char in "*?["):
            matches = sorted(glob.glob(pattern))
            if not matches:
                logger.error("אין קבצים שמתאימים ל-%s", pattern)
            paths += [Path(match) for match in matches]
        else:
            paths.append(Path(pattern))
    return paths


def main(argv: list[str] | None = None, reader: Reader | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s: %(message)s",
    )

    output_format = "html" if args.html_only else args.format
    renderer = HtmlRenderer(footer=f"וריאציה מחוללת (seed {args.seed}) - לא המסמך המקורי")

    failures = 0
    for pdf_path in expand_inputs(args.pdfs):
        try:
            result = process_pdf(
                pdf_path, args.output, args.seed, output_format,
                reader=reader or read_with_ocr,
                transform_report=lambda report, seed: transform(report, seed=seed),
                render=renderer.render,
            )
            print(f"{pdf_path} -> {result}")
        except AttendanceError as error:           # שגיאה צפויה: הודעה קצרה, בלי traceback
            logger.error("%s: %s", pdf_path, error)
            failures += 1
        except Exception as error:                 # באג או שגיאת מערכת: traceback רק עם -v
            logger.error("%s: שגיאה לא צפויה: %s", pdf_path, error, exc_info=args.verbose)
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
