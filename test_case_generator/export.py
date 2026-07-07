"""
export.py — Export Agent
---------------------------
Writes the final validated test case list to a formatted .xlsx file.
"""

from typing import List, Dict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

COLUMNS = [
    ("id", "Test Case ID"),
    ("module", "Module"),
    ("type", "Type"),
    ("title", "Title"),
    ("precondition", "Precondition"),
    ("steps", "Steps"),
    ("expected_result", "Expected Result"),
    ("priority", "Priority"),
    ("regression", "Regression Suite"),
]

TYPE_FILL = {
    "Positive": "C6EFCE",
    "Negative": "FFC7CE",
    "Edge": "FFEB9C",
}


def export_to_excel(test_cases: List[Dict], output_path: str):
    wb = Workbook()
    ws = wb.active
    ws.title = "Test Cases"

    # Header row
    for col_idx, (_, header) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2F5496")
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Data rows
    for row_idx, case in enumerate(test_cases, start=2):
        for col_idx, (key, _) in enumerate(COLUMNS, start=1):
            value = case.get(key, "")
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if key == "type" and value in TYPE_FILL:
                cell.fill = PatternFill("solid", fgColor=TYPE_FILL[value])

    # Column widths
    widths = [12, 18, 10, 30, 25, 45, 30, 10, 16]
    for col_idx, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.freeze_panes = "A2"

    try:
        wb.save(output_path)
    except PermissionError:
        raise RuntimeError(
            f"Could not save '{output_path}' — the file is likely still open in Excel. "
            f"Close it and run the pipeline again."
        )

    print(f"[export] Wrote {len(test_cases)} test case(s) to {output_path}")
