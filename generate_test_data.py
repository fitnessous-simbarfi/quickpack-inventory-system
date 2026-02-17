"""
Generate a test Excel spreadsheet for bulk uploading inventory data.
Run this script to create 'quickpack_test_data.xlsx' in the current directory.

Data is sorted by: Paper Type > GSM > Vendor > Reel Width

Usage:
    python generate_test_data.py
"""
import random
from datetime import date, timedelta

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# --- Reference Data (must match what's in the database) ---

VENDORS = [
    'VLB', 'VAREL', 'IP', 'KLB', 'KORAB', 'PORTO', 'MON', 'EAPM',
    'ML', 'S.W.T.L', 'WKL', 'W.T.T.L', 'UG / EGY', 'R-2000',
    'SAICA C.W.T.L', 'MONDI', 'JUJA', 'PPM'
]

PAPER_TYPES = [
    'B Test Liner', 'Brown Kraft', 'Flower Kraft', 'Flutting',
    'Kore Kraft', 'Kraft Liner', 'Nyati Kraft', 'Test Liner',
    'WTTL', 'White Kraft'
]

GSM_VALUES = [110, 115, 120, 125, 130, 135, 150, 160, 165, 175, 225]

REEL_WIDTHS = [
    780, 800, 820, 850, 900, 910, 950, 1000, 1015, 1050, 1070, 1100,
    1120, 1150, 1170, 1200, 1250, 1270, 1300, 1320, 1350, 1370, 1400,
    1450, 1500, 1800, 1850, 2000, 2330, 2450, 2500
]

CLIENTS = [
    '', 'Client A', 'Client B', 'Client C', 'Production Line',
    'Export Order', 'Local Delivery', ''
]

# --- Configuration ---
NUM_ROWS = 50
START_DATE = date(2025, 1, 1)
END_DATE = date(2026, 1, 31)


def random_date(start, end):
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta))


def generate_test_data():
    wb = openpyxl.Workbook()

    # --- Sheet 1: Inventory Data ---
    ws = wb.active
    ws.title = "Inventory Data"

    headers = [
        'Paper Type',
        'Paper Grade (GSM)',
        'Vendor',
        'Paper Size / Reel Width (mm)',
        'Reel ID Number',
        'Reel Weight (kg)',
        'Date Received (YYYY-MM-DD)',
        'To Client/Production'
    ]

    # Style headers
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="0066CC", end_color="0066CC", fill_type="solid")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')
        cell.border = thin_border

    widths = [18, 20, 20, 28, 22, 18, 25, 25]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = width

    # Generate raw rows first, then sort
    rows = []
    for i in range(1, NUM_ROWS + 1):
        paper_type = random.choice(PAPER_TYPES)
        gsm = random.choice(GSM_VALUES)
        vendor = random.choice(VENDORS)
        reel_width = random.choice(REEL_WIDTHS)
        reel_id = f"QP-{i:05d}"
        weight = round(random.uniform(150.0, 2500.0), 2)
        recv_date = random_date(START_DATE, END_DATE)
        client = random.choice(CLIENTS)

        rows.append({
            'paper_type': paper_type,
            'gsm': gsm,
            'vendor': vendor,
            'reel_width': reel_width,
            'reel_id': reel_id,
            'weight': weight,
            'date': recv_date,
            'client': client,
        })

    # Sort by Paper Type > GSM > Vendor > Reel Width
    rows.sort(key=lambda r: (r['paper_type'], r['gsm'], r['vendor'], r['reel_width']))

    # Write sorted rows
    for i, r in enumerate(rows):
        row_num = i + 2  # row 1 is headers

        ws.cell(row=row_num, column=1, value=r['paper_type'])
        ws.cell(row=row_num, column=2, value=r['gsm'])
        ws.cell(row=row_num, column=3, value=r['vendor'])
        ws.cell(row=row_num, column=4, value=r['reel_width'])
        ws.cell(row=row_num, column=5, value=r['reel_id'])
        ws.cell(row=row_num, column=6, value=r['weight'])
        ws.cell(row=row_num, column=7, value=r['date'].strftime('%Y-%m-%d'))
        ws.cell(row=row_num, column=8, value=r['client'])

        for col in range(1, 9):
            ws.cell(row=row_num, column=col).border = thin_border

    # --- Sheet 2: Reference Data ---
    ref_ws = wb.create_sheet("Reference Data")
    ref_headers = ["Paper Types", "GSM Values", "Vendors", "Reel Widths (mm)"]
    for col, h in enumerate(ref_headers, 1):
        cell = ref_ws.cell(row=1, column=col, value=h)
        cell.font = Font(bold=True)

    for i, pt in enumerate(PAPER_TYPES, 2):
        ref_ws.cell(row=i, column=1, value=pt)
    for i, g in enumerate(GSM_VALUES, 2):
        ref_ws.cell(row=i, column=2, value=g)
    for i, v in enumerate(VENDORS, 2):
        ref_ws.cell(row=i, column=3, value=v)
    for i, w in enumerate(REEL_WIDTHS, 2):
        ref_ws.cell(row=i, column=4, value=w)

    for col in range(1, 5):
        ref_ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 22

    # Save
    filename = 'UPLOAD_THIS_quickpack_test_data.xlsx'
    wb.save(filename)
    print(f"Generated {filename} with {NUM_ROWS} test rows.")
    print(f"Date range: {START_DATE} to {END_DATE}")
    print(f"Paper Types: {len(PAPER_TYPES)} types")
    print(f"Sorted by: Paper Type > GSM > Vendor > Reel Width")


if __name__ == '__main__':
    generate_test_data()
