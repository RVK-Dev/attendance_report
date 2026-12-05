"""tests/test_table_cells.py - קריאת טבלת סוג B תא אחרי תא."""
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

pytest.importorskip("cv2")

from attendance_report.parsing.table_cells import (
    TypeBTable, find_cells, group_rows, ocr_pdf_cells, to_text,
)

INPUT = Path(__file__).parent.parent / "input_pdfs"


def make_grid_page(rows=3, columns=3) -> Image.Image:
    """עמוד בגודל A4 ב-300 DPI עם רשת של תאים."""
    image = Image.new("L", (2480, 3509), 255)
    draw = ImageDraw.Draw(image)
    left, top, cell_w, cell_h = 600, 800, 300, 60
    for r in range(rows + 1):
        y = top + r * cell_h
        draw.line((left, y, left + columns * cell_w, y), fill=0, width=3)
    for c in range(columns + 1):
        x = left + c * cell_w
        draw.line((x, top, x, top + rows * cell_h), fill=0, width=3)
    return image


def test_find_cells_finds_every_cell_of_a_grid():
    import numpy as np
    gray = np.array(make_grid_page(rows=3, columns=3))
    assert len(find_cells(gray)) == 9


def test_group_rows_orders_rows_top_down_and_cells_right_to_left():
    boxes = [(100, 500, 100, 50), (300, 500, 100, 50), (100, 100, 100, 50), (300, 102, 100, 50)]
    rows = group_rows(boxes)
    assert len(rows) == 2
    assert rows[0] == [(300, 102, 100, 50), (100, 100, 100, 50)]     # השורה העליונה, ימין ראשון
    assert rows[1] == [(300, 500, 100, 50), (100, 500, 100, 50)]


def test_group_rows_of_nothing_is_empty():
    assert group_rows([]) == []


def test_to_text_format_is_fixed():
    table = TypeBTable(
        summary=("20", "84.00", "30.65", "2574.60"),
        rows=(("1/9/22", "8:30", "12:00", "3.50"), ("3/9/22", "", "", "")),
    )
    assert to_text(table) == (
        "summary: 20 | 84.00 | 30.65 | 2574.60\n"
        "row: 1/9/22 | 8:30 | 12:00 | 3.50\n"
        "row: 3/9/22 |  |  | \n"
    )


@pytest.mark.skipif(not (INPUT / "n_r_5_n.pdf").exists(), reason="input_pdfs/n_r_5_n.pdf לא נמצא")
def test_real_file_n_r_5_n():
    lines = ocr_pdf_cells(INPUT / "n_r_5_n.pdf").splitlines()
    assert lines[0] == "summary: 20 | 84.00 | 30.65 | 2574.60"
    assert len(lines) - 1 == 31                                   # 30 ימים בספטמבר + 1/10
    assert sum(line.endswith("| 8:30 | 12:00 | 3.50") for line in lines) >= 22


@pytest.mark.skipif(not (INPUT / "n_r_10_n.pdf").exists(), reason="input_pdfs/n_r_10_n.pdf לא נמצא")
def test_real_file_n_r_10_n():
    lines = ocr_pdf_cells(INPUT / "n_r_10_n.pdf").splitlines()
    assert lines[0] == "summary: 21 | 63.02 | 32.35 | 2038.59"
    assert len(lines) - 1 == 31                                   # 31 ימים בינואר
    assert any(line.endswith("| 8:01 | 11:05 | 3.07") for line in lines)
