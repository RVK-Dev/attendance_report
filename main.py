"""main.py - נקודת כניסה לנוחות: python main.py input_pdfs/report.pdf --seed 3

אותו דבר כמו הפקודה attendance-report (אחרי pip install -e .)."""
import sys

from attendance_report.cli import main

if __name__ == "__main__":
    sys.exit(main())
