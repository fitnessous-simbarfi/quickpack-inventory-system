"""
Generate a Quickpack Limited Daily Stock Sheet in the same format
as the physical spreadsheet used by the company.

Layout:
  - Row 1: Title "QUICKPACK LIMITED - DAILY STOCK SHEET"
  - Row 2: Material Type headings (merged across their GSM/Vendor columns)
  - Row 3: GSM values
  - Row 4: Vendor names
  - Column A (from row 5): Reel Widths
  - Body: Weight values (kg)
  - Last data row: TOTAL

Usage:
    python generate_stock_sheet.py
"""
import random
from datetime import date

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# --- Column definitions: (Material Type, GSM, Vendor) ---
# Each tuple becomes one column. Grouped by Material Type.

COLUMNS = [
    # B TEST LINER
    ('B Test Liner', 125, 'JUJA'),
    ('B Test Liner', 150, 'PPM'),

    # BROWN KRAFT
    ('Brown Kraft', 125, 'VAREL'),
    ('Brown Kraft', 150, 'PORTO'),
    ('Brown Kraft', 175, 'MON'),

    # FLOWER KRAFT
    ('Flower Kraft', 115, 'KLB'),
    ('Flower Kraft', 130, 'EAPM'),

    # FLUTTING
    ('Flutting', 120, 'JUJA'),
    ('Flutting', 175, 'VAREL'),
    ('Flutting', 120, 'MONDI'),
    ('Flutting', 125, 'PPM'),

    # KORE KRAFT
    ('Kore Kraft', 150, 'PORTO'),
    ('Kore Kraft', 175, 'S.W.T.L'),

    # KRAFT LINER
    ('Kraft Liner', 115, 'KLB'),
    ('Kraft Liner', 125, 'VAREL'),
    ('Kraft Liner', 125, 'IP'),
    ('Kraft Liner', 130, 'KORAB'),
    ('Kraft Liner', 150, 'PORTO'),
    ('Kraft Liner', 175, 'MON'),
    ('Kraft Liner', 125, 'EAPM'),
    ('Kraft Liner', 150, 'EAPM'),
    ('Kraft Liner', 175, 'S.W.T.L'),
    ('Kraft Liner', 115, 'WKL'),
    ('Kraft Liner', 115, 'W.T.T.L'),
    ('Kraft Liner', 150, 'ML'),

    # NYATI KRAFT
    ('Nyati Kraft', 125, 'UG / EGY'),
    ('Nyati Kraft', 150, 'MONDI'),

    # TEST LINER
    ('Test Liner', 125, 'PPM'),
    ('Test Liner', 150, 'JUJA'),
    ('Test Liner', 125, 'JUJA'),
    ('Test Liner', 110, 'JUJA'),
    ('Test Liner', 120, 'JUJA'),
    ('Test Liner', 135, 'JUJA'),

    # WHITE KRAFT
    ('White Kraft', 115, 'VAREL'),
    ('White Kraft', 150, 'EAPM'),
    ('White Kraft', 115, 'SAICA C.W.T.L'),
    ('White Kraft', 135, 'SAICA C.W.T.L'),
    ('White Kraft', 130, 'R-2000'),

    # WTTL
    ('WTTL', 125, 'W.T.T.L'),
    ('WTTL', 150, 'WKL'),
]

REEL_WIDTHS = [
    780, 800, 820, 850, 900, 905, 1000, 1100, 1150,
    1200, 1250, 1350, 1370, 1400, 1500, 1800, 1850,
    2000, 2330, 2450, 2500
]


def generate_stock_sheet():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Daily Stock Sheet"

    # --- Styles ---
    title_font = Font(bold=True, size=14)
    subtitle_font = Font(bold=True, size=11)

    material_font = Font(bold=True, color="FFFFFF", size=10)
    material_fills = {
        'B Test Liner': PatternFill(start_color="7B2D8E", end_color="7B2D8E", fill_type="solid"),
        'Brown Kraft':  PatternFill(start_color="8B4513", end_color="8B4513", fill_type="solid"),
        'Flower Kraft': PatternFill(start_color="CC5599", end_color="CC5599", fill_type="solid"),
        'Flutting':     PatternFill(start_color="B8860B", end_color="B8860B", fill_type="solid"),
        'Kore Kraft':   PatternFill(start_color="2E8B57", end_color="2E8B57", fill_type="solid"),
        'Kraft Liner':  PatternFill(start_color="2E5090", end_color="2E5090", fill_type="solid"),
        'Nyati Kraft':  PatternFill(start_color="4682B4", end_color="4682B4", fill_type="solid"),
        'Test Liner':   PatternFill(start_color="A0522D", end_color="A0522D", fill_type="solid"),
        'White Kraft':  PatternFill(start_color="6B8E23", end_color="6B8E23", fill_type="solid"),
        'WTTL':         PatternFill(start_color="556B2F", end_color="556B2F", fill_type="solid"),
    }

    gsm_font = Font(bold=True, size=9)
    gsm_fill = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")

    vendor_font = Font(bold=True, size=8)
    vendor_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")

    width_font = Font(bold=True, size=9)
    width_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")

    total_font = Font(bold=True, size=10, color="FFFFFF")
    total_fill = PatternFill(start_color="333333", end_color="333333", fill_type="solid")

    data_font = Font(size=9)
    center = Alignment(horizontal='center', vertical='center')
    right_align = Alignment(horizontal='right', vertical='center')

    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # --- Layout constants ---
    TITLE_ROW = 1
    MATERIAL_ROW = 2    # Material Type headings (merged)
    GSM_ROW = 3          # GSM values
    VENDOR_ROW = 4       # Vendor names
    DATA_START_ROW = 5   # First reel width row
    DATA_COL_START = 2   # Column B (Column A = reel widths)

    # --- Title ---
    ws.cell(row=TITLE_ROW, column=1, value="QUICKPACK LIMITED - DAILY STOCK SHEET")
    ws.cell(row=TITLE_ROW, column=1).font = title_font

    today = date.today()
    date_str = today.strftime("As at %d %B %Y")
    ws.cell(row=TITLE_ROW, column=8, value=date_str)
    ws.cell(row=TITLE_ROW, column=8).font = subtitle_font

    # --- Row headers (Reel Width label) ---
    ws.cell(row=MATERIAL_ROW, column=1, value="")
    ws.cell(row=GSM_ROW, column=1, value="GSM")
    ws.cell(row=GSM_ROW, column=1).font = gsm_font
    ws.cell(row=GSM_ROW, column=1).fill = gsm_fill
    ws.cell(row=GSM_ROW, column=1).alignment = center
    ws.cell(row=GSM_ROW, column=1).border = thin_border

    ws.cell(row=VENDOR_ROW, column=1, value="Vendor")
    ws.cell(row=VENDOR_ROW, column=1).font = vendor_font
    ws.cell(row=VENDOR_ROW, column=1).fill = vendor_fill
    ws.cell(row=VENDOR_ROW, column=1).alignment = center
    ws.cell(row=VENDOR_ROW, column=1).border = thin_border

    # --- Build column headers ---
    # Group columns by material type to find merge ranges
    material_groups = {}
    for idx, (mat, gsm, vendor) in enumerate(COLUMNS):
        if mat not in material_groups:
            material_groups[mat] = []
        material_groups[mat].append(idx)

    # Write Material Type merged headers (Row 2)
    for mat, indices in material_groups.items():
        start_col = DATA_COL_START + indices[0]
        end_col = DATA_COL_START + indices[-1]

        if start_col < end_col:
            ws.merge_cells(
                start_row=MATERIAL_ROW, start_column=start_col,
                end_row=MATERIAL_ROW, end_column=end_col
            )

        cell = ws.cell(row=MATERIAL_ROW, column=start_col, value=mat.upper())
        cell.font = material_font
        cell.fill = material_fills.get(mat, material_fills['Kraft Liner'])
        cell.alignment = center
        cell.border = thin_border

        # Apply fill/border to all merged cells
        for c in range(start_col, end_col + 1):
            ws.cell(row=MATERIAL_ROW, column=c).fill = material_fills.get(mat, material_fills['Kraft Liner'])
            ws.cell(row=MATERIAL_ROW, column=c).border = thin_border

    # Write GSM row (Row 3) and Vendor row (Row 4)
    for idx, (mat, gsm, vendor) in enumerate(COLUMNS):
        col = DATA_COL_START + idx

        gsm_cell = ws.cell(row=GSM_ROW, column=col, value=gsm)
        gsm_cell.font = gsm_font
        gsm_cell.fill = gsm_fill
        gsm_cell.alignment = center
        gsm_cell.border = thin_border

        vendor_cell = ws.cell(row=VENDOR_ROW, column=col, value=vendor)
        vendor_cell.font = vendor_font
        vendor_cell.fill = vendor_fill
        vendor_cell.alignment = center
        vendor_cell.border = thin_border

    # TOTAL column header
    total_col = DATA_COL_START + len(COLUMNS)
    ws.cell(row=MATERIAL_ROW, column=total_col, value="TOTAL")
    ws.cell(row=MATERIAL_ROW, column=total_col).font = total_font
    ws.cell(row=MATERIAL_ROW, column=total_col).fill = total_fill
    ws.cell(row=MATERIAL_ROW, column=total_col).alignment = center
    ws.cell(row=MATERIAL_ROW, column=total_col).border = thin_border
    ws.merge_cells(
        start_row=MATERIAL_ROW, start_column=total_col,
        end_row=VENDOR_ROW, end_column=total_col
    )

    # --- Write Reel Width rows with random data ---
    for row_idx, width in enumerate(REEL_WIDTHS):
        row = DATA_START_ROW + row_idx

        # Reel Width in column A
        w_cell = ws.cell(row=row, column=1, value=width)
        w_cell.font = width_font
        w_cell.fill = width_fill
        w_cell.alignment = center
        w_cell.border = thin_border

        row_total = 0

        for col_idx in range(len(COLUMNS)):
            col = DATA_COL_START + col_idx

            # ~40% chance a cell has data (sparse like the real sheet)
            if random.random() < 0.40:
                # Generate realistic weight: most between 500-5000, some larger
                weight = round(random.choice([
                    random.uniform(200, 1500),
                    random.uniform(1500, 4000),
                    random.uniform(4000, 10000),
                    random.uniform(10000, 25000),
                ]), 0)
                value = int(weight)
            else:
                value = 0

            cell = ws.cell(row=row, column=col, value=value if value > 0 else None)
            cell.font = data_font
            cell.alignment = right_align
            cell.border = thin_border

            if value > 0:
                row_total += value

        # Row total
        t_cell = ws.cell(row=row, column=total_col, value=row_total if row_total > 0 else None)
        t_cell.font = Font(bold=True, size=9)
        t_cell.alignment = right_align
        t_cell.border = thin_border

    # --- TOTAL row at the bottom ---
    total_row = DATA_START_ROW + len(REEL_WIDTHS)

    tw_cell = ws.cell(row=total_row, column=1, value="TOTAL")
    tw_cell.font = total_font
    tw_cell.fill = total_fill
    tw_cell.alignment = center
    tw_cell.border = thin_border

    grand_total = 0
    for col_idx in range(len(COLUMNS)):
        col = DATA_COL_START + col_idx
        col_total = 0

        for row_idx in range(len(REEL_WIDTHS)):
            row = DATA_START_ROW + row_idx
            val = ws.cell(row=row, column=col).value
            if val:
                col_total += val

        cell = ws.cell(row=total_row, column=col, value=col_total if col_total > 0 else None)
        cell.font = total_font
        cell.fill = total_fill
        cell.alignment = right_align
        cell.border = thin_border
        grand_total += col_total

    # Grand total
    gt_cell = ws.cell(row=total_row, column=total_col, value=grand_total)
    gt_cell.font = Font(bold=True, size=11, color="FFFFFF")
    gt_cell.fill = total_fill
    gt_cell.alignment = right_align
    gt_cell.border = thin_border

    # --- Column widths ---
    ws.column_dimensions['A'].width = 10  # Reel Width column
    for col_idx in range(len(COLUMNS)):
        col_letter = get_column_letter(DATA_COL_START + col_idx)
        ws.column_dimensions[col_letter].width = 10
    ws.column_dimensions[get_column_letter(total_col)].width = 12

    # --- Freeze panes (freeze headers + reel width column) ---
    ws.freeze_panes = 'B5'

    # --- Print settings ---
    ws.sheet_properties.pageSetUpPr = openpyxl.worksheet.properties.PageSetupProperties(fitToPage=True)
    ws.page_setup.orientation = 'landscape'

    # Save
    filename = 'quickpack_daily_stock_sheet.xlsx'
    wb.save(filename)
    print(f"Generated: {filename}")
    print(f"  Material Types: {len(material_groups)}")
    print(f"  Data columns: {len(COLUMNS)}")
    print(f"  Reel widths: {len(REEL_WIDTHS)}")
    print(f"  Grand total: {grand_total:,.0f} kg")


if __name__ == '__main__':
    generate_stock_sheet()
