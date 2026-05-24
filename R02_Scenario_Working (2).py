import numpy as np

FX    = 280
NET_K = 0.084

scenarios = [
    ("Status Quo",         0.35, [600, 700, 817, 950, 1100]),
    ("Partial IMF Reform", 0.25, [500, 433, 333, 283, 233]),
    ("CAPM Collect & Pay", 0.20, [400, 300, 200, 150, 117]),
    ("Deterioration",      0.15, [733, 967, 1250, 1600, 2050]),
    ("Partial Write-off",  0.05, [1167, 667, 533, 433, 367]),
]

print(f"{'Scenario':<25} {'Prob':>5}  {'Y1':>6} {'Y2':>6} {'Y3':>6} {'Y4':>6} {'Y5':>6}  {'5yr Total':>10}")
print("-" * 85)

pw_yr   = [0.0] * 5
pw_mean = 0.0

for name, prob, orbs in scenarios:
    impacts = [round(orb * NET_K / FX * 1000) for orb in orbs]
    total   = sum(impacts)
    pw_mean += prob * total
    for yr in range(5):
        pw_yr[yr] += prob * impacts[yr]

    row  = f"{name:<25} {prob*100:>4.0f}%  "
    row += " ".join(f"{v:>6}" for v in impacts)
    row += f"  {total:>10}"
    print(row)

print("-" * 85)
pw_row  = f"{'Prob-Weighted Mean':<25} {'100%':>5}  "
pw_row += " ".join(f"{round(v):>6}" for v in pw_yr)
pw_row += f"  {pw_mean:>10.0f}"
print(pw_row)


# ============================================================
# EXCEL EXPORT - Beautifully formatted workbook
# ============================================================
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.formatting.rule import DataBarRule, ColorScaleRule

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)
OUTPUT_XLSX = os.path.join(OUTPUT_DIR, "R02_Scenario_Results.xlsx")

NAVY       = "1F3864"
TEAL       = "2E75B6"
LIGHT_BLUE = "D9E1F2"
SOFT_GREY  = "F2F2F2"
ACCENT_GLD = "FFF2CC"
GOLD_DARK  = "BF8F00"
WHITE      = "FFFFFF"

thin   = Side(border_style="thin",   color="B4B4B4")
medium = Side(border_style="medium", color=NAVY)
BORDER_ALL = Border(left=thin, right=thin, top=thin, bottom=thin)
BORDER_HDR = Border(left=thin, right=thin, top=medium, bottom=medium)

FONT_TITLE   = Font(name="Calibri", size=18, bold=True, color=WHITE)
FONT_SECTION = Font(name="Calibri", size=12, bold=True, color=WHITE)
FONT_HEADER  = Font(name="Calibri", size=11, bold=True, color=WHITE)
FONT_BODY    = Font(name="Calibri", size=11, color="1F1F1F")
FONT_BODY_B  = Font(name="Calibri", size=11, bold=True, color="1F1F1F")
FONT_METRIC  = Font(name="Calibri", size=11, bold=True, color=NAVY)
FONT_FOOT    = Font(name="Calibri", size=9,  italic=True, color="595959")
FONT_TOTAL   = Font(name="Calibri", size=12, bold=True, color=WHITE)

FILL_TITLE   = PatternFill("solid", fgColor=NAVY)
FILL_SECTION = PatternFill("solid", fgColor=TEAL)
FILL_HEADER  = PatternFill("solid", fgColor=NAVY)
FILL_ALT     = PatternFill("solid", fgColor=SOFT_GREY)
FILL_GOLD    = PatternFill("solid", fgColor=ACCENT_GLD)
FILL_TOTAL   = PatternFill("solid", fgColor=GOLD_DARK)

CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT   = Alignment(horizontal="left",   vertical="center", indent=1)
RIGHT  = Alignment(horizontal="right",  vertical="center", indent=1)


wb = Workbook()
ws = wb.active
ws.title = "Scenario Analysis"
ws.sheet_view.showGridLines = False

col_widths = [30, 10, 12, 12, 12, 12, 12, 15]
for i, w in enumerate(col_widths, start=1):
    ws.column_dimensions[get_column_letter(i)].width = w

ws.merge_cells("A1:H1")
t = ws["A1"]; t.value = "R02 - Scenario-Based Working Capital Impact"
t.font, t.fill, t.alignment = FONT_TITLE, FILL_TITLE, CENTER
ws.row_dimensions[1].height = 32

ws.merge_cells("A2:H2")
s = ws["A2"]; s.value = f"Net Margin K = {NET_K:.1%}  |  FX = PKR {FX}/USD  |  All values in USD Million"
s.font, s.alignment = FONT_FOOT, CENTER

ws.merge_cells("A4:H4")
sec = ws["A4"]; sec.value = "Scenario Impact Table  (USD M per year)"
sec.font, sec.fill, sec.alignment = FONT_SECTION, FILL_SECTION, CENTER
ws.row_dimensions[4].height = 22

hdrs = ["Scenario", "Prob", "Year 1", "Year 2", "Year 3", "Year 4", "Year 5", "5-Yr Total"]
for j, h in enumerate(hdrs, start=1):
    c = ws.cell(row=5, column=j, value=h)
    c.font, c.fill, c.alignment, c.border = FONT_HEADER, FILL_HEADER, CENTER, BORDER_HDR
ws.row_dimensions[5].height = 24

for idx, (name, prob, orbs) in enumerate(scenarios):
    impacts = [round(orb * NET_K / FX * 1000) for orb in orbs]
    total   = sum(impacts)
    r = 6 + idx

    cells = [
        (1, name,    FONT_BODY_B, LEFT),
        (2, prob,    FONT_METRIC, CENTER),
        *[(3+k, impacts[k], FONT_METRIC, RIGHT) for k in range(5)],
        (8, total,   FONT_METRIC, RIGHT),
    ]
    for col, val, font, align in cells:
        c = ws.cell(row=r, column=col, value=val)
        c.font, c.alignment, c.border = font, align, BORDER_ALL
        if col == 2:
            c.number_format = '0.0%'
        elif col >= 3:
            c.number_format = '"USD "#,##0" M"'
        if idx % 2 == 1:
            c.fill = FILL_ALT

pw_r = 6 + len(scenarios)
for j in range(1, 9):
    ws.cell(row=pw_r, column=j).fill = FILL_TOTAL
    ws.cell(row=pw_r, column=j).font = FONT_TOTAL
    ws.cell(row=pw_r, column=j).border = BORDER_ALL
    ws.cell(row=pw_r, column=j).alignment = CENTER if j <= 2 else RIGHT

ws.cell(row=pw_r, column=1, value="Prob-Weighted Mean")
ws.cell(row=pw_r, column=2, value=1.0).number_format = '0%'
for k in range(5):
    c = ws.cell(row=pw_r, column=3+k, value=round(pw_yr[k]))
    c.number_format = '"USD "#,##0" M"'
ws.cell(row=pw_r, column=8, value=round(pw_mean)).number_format = '"USD "#,##0" M"'
ws.row_dimensions[pw_r].height = 24

ws.conditional_formatting.add(
    f"H6:H{5+len(scenarios)}",
    DataBarRule(start_type='min', end_type='max', color=TEAL,
                showValue=True, minLength=10, maxLength=90)
)

for col_letter in ["C", "D", "E", "F", "G"]:
    ws.conditional_formatting.add(
        f"{col_letter}6:{col_letter}{5+len(scenarios)}",
        ColorScaleRule(start_type='min', start_color="63BE7B",
                       mid_type='percentile', mid_value=50, mid_color="FFEB84",
                       end_type='max', end_color="F8696B")
    )

chart = BarChart()
chart.type = "col"
chart.style = 12
chart.title = "Probability-Weighted Yearly Impact (USD M)"
chart.y_axis.title = "USD Million"
chart.x_axis.title = "Year"

ws.cell(row=pw_r+3, column=1, value="Year").font = FONT_BODY_B
ws.cell(row=pw_r+3, column=2, value="Prob-Weighted Impact").font = FONT_BODY_B
for k in range(5):
    ws.cell(row=pw_r+4+k, column=1, value=f"Year {k+1}").font = FONT_BODY
    ws.cell(row=pw_r+4+k, column=2, value=round(pw_yr[k])).number_format = '#,##0'

data = Reference(ws, min_col=2, min_row=pw_r+3, max_row=pw_r+8, max_col=2)
cats = Reference(ws, min_col=1, min_row=pw_r+4, max_row=pw_r+8)
chart.add_data(data, titles_from_data=True)
chart.set_categories(cats)
chart.height = 9
chart.width  = 18
ws.add_chart(chart, f"D{pw_r+3}")

pie = PieChart()
pie.title = "5-Yr Impact Contribution by Scenario"
pie_data_start = pw_r + 12
ws.cell(row=pie_data_start, column=1, value="Scenario").font = FONT_BODY_B
ws.cell(row=pie_data_start, column=2, value="Weighted 5-Yr Total").font = FONT_BODY_B
for idx, (name, prob, orbs) in enumerate(scenarios):
    impacts = [round(orb * NET_K / FX * 1000) for orb in orbs]
    weighted_total = prob * sum(impacts)
    ws.cell(row=pie_data_start+1+idx, column=1, value=name).font = FONT_BODY
    ws.cell(row=pie_data_start+1+idx, column=2, value=round(weighted_total)).number_format = '#,##0'

labels = Reference(ws, min_col=1, min_row=pie_data_start+1, max_row=pie_data_start+len(scenarios))
pdata  = Reference(ws, min_col=2, min_row=pie_data_start,   max_row=pie_data_start+len(scenarios))
pie.add_data(pdata, titles_from_data=True)
pie.set_categories(labels)
pie.height = 9
pie.width  = 14
ws.add_chart(pie, f"D{pie_data_start}")

foot_r = pie_data_start + len(scenarios) + 12
ws.merge_cells(start_row=foot_r, start_column=1, end_row=foot_r, end_column=8)
fc = ws.cell(row=foot_r, column=1,
             value="Generated by R02_Scenario_Working.py  |  Probability-weighted scenario impact analysis")
fc.font, fc.alignment = FONT_FOOT, CENTER

ws.freeze_panes = "A6"

wb.save(OUTPUT_XLSX)
print(f"\nExcel saved -> {OUTPUT_XLSX}")
