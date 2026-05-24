import numpy as np

SEED    = 42
N       = 10_000
HORIZON = 60
FX      = 280

ORB_START = 600
REVENUE   = 18.0
WACC_MU   = 0.12
WACC_SIG  = 0.015
BR_MU     = 0.15
BR_SIG    = 0.02

CR_A1, CR_B1 = 4.0, 6.0
CR_A2, CR_B2 = 6.4, 4.2
DUR_MIN, DUR_MODE, DUR_MAX = 8, 20, 40
WO_A,  WO_B  = 1.5, 8.0
WOR_MIN, WOR_MODE, WOR_MAX = 0.10, 0.25, 0.60
REF_MIN, REF_MAX = 0.15, 0.45
GROWTH_MU,  GROWTH_SIG  = 0.18, 0.05
P_R1_R2 = 0.12
P_R2_R1 = 0.60

np.random.seed(SEED)

p12 = 1 - (1 - P_R1_R2) ** (1/12)
p21 = 1 - (1 - P_R2_R1) ** (1/12)

five_yr = np.zeros(N)
yr_arr  = np.zeros((N, 5))
opp_arr = np.zeros(N)
cr_arr  = np.zeros(N)
fp_arr  = np.zeros(N)
r2_arr  = np.zeros(N)

for i in range(N):
    wacc   = np.clip(np.random.normal(WACC_MU,  WACC_SIG), 0.06, 0.20)
    borrow = np.clip(np.random.normal(BR_MU,    BR_SIG),   0.08, 0.25)
    p_wo   = np.random.beta(WO_A, WO_B)
    wo_rat = np.random.triangular(WOR_MIN, WOR_MODE, WOR_MAX)
    dur    = np.random.triangular(DUR_MIN, DUR_MODE, DUR_MAX)
    p_ref  = np.random.uniform(REF_MIN, REF_MAX)
    g_i    = np.clip(np.random.normal(GROWTH_MU, GROWTH_SIG), -0.40, 0.60)

    orb    = float(ORB_START)
    regime = 1
    r2_mo  = 0
    t_opp  = 0.0
    t_cr   = 0.0
    t_fp   = 0.0

    for yr in range(5):
        yr_tot = 0.0
        for mo in range(12):
            u = np.random.uniform()
            if regime == 1 and u < p12:
                regime = 2
            elif regime == 2 and u < p21:
                regime = 1
            if regime == 2:
                r2_mo += 1

            if regime == 1:
                c = np.clip(np.random.beta(CR_A1, CR_B1), 0.05, 0.95)
            else:
                c = np.clip(np.random.beta(CR_A2, CR_B2), 0.05, 0.95)

            wo_val = wo_rat * orb if np.random.uniform() < (p_wo / HORIZON) else 0.0
            g_mo   = (g_i / 12) * (1 - p_ref * 0.5)
            orb    = max(0.0, orb + REVENUE + orb * g_mo - c * orb - wo_val)

            opp    = orb * (wacc   / 12) * (dur / 12)
            cr_c   = orb * (p_wo   / HORIZON) * wo_rat
            fp_c   = orb * max(0.0, (borrow - wacc) / 12) * (dur / 12)

            yr_tot += opp + cr_c + fp_c
            t_opp  += opp
            t_cr   += cr_c
            t_fp   += fp_c

        yr_arr[i, yr] = yr_tot / FX * 1000

    five_yr[i] = (t_opp + t_cr + t_fp) / FX * 1000
    opp_arr[i] = t_opp / FX * 1000
    cr_arr[i]  = t_cr  / FX * 1000
    fp_arr[i]  = t_fp  / FX * 1000
    r2_arr[i]  = r2_mo / HORIZON * 100

mean_5yr = np.mean(five_yr)
med_5yr  = np.median(five_yr)
std_5yr  = np.std(five_yr)
p10      = np.percentile(five_yr, 10)
p90      = np.percentile(five_yr, 90)
var95    = np.percentile(five_yr, 95)
cvar95   = np.mean(five_yr[five_yr >= var95])

print(f"Mean    : USD {mean_5yr:.1f}M  (USD {mean_5yr/5:.1f}M/yr)")
print(f"Median  : USD {med_5yr:.1f}M")
print(f"Std Dev : USD {std_5yr:.1f}M")
print(f"P10     : USD {p10:.1f}M")
print(f"P90     : USD {p90:.1f}M")
print(f"VaR95   : USD {var95:.1f}M")
print(f"CVaR95  : USD {cvar95:.1f}M")
print()
print(f"Opp Cost   : USD {np.mean(opp_arr):.1f}M  ({np.mean(opp_arr)/mean_5yr*100:.1f}%)")
print(f"Credit Risk: USD {np.mean(cr_arr):.1f}M   ({np.mean(cr_arr)/mean_5yr*100:.1f}%)")
print(f"Fin Premium: USD {np.mean(fp_arr):.1f}M  ({np.mean(fp_arr)/mean_5yr*100:.1f}%)")
print()
for yr in range(5):
    print(f"Year {yr+1}: USD {np.mean(yr_arr[:,yr]):.1f}M")
print()
print(f"Regime-2 freq: {np.mean(r2_arr):.1f}%")
print()
for cp in [100, 500, 1000, 2000, 5000, 10000]:
    s = five_yr[:cp]
    print(f"N={cp:>6,}  Mean={np.mean(s):.1f}  P90={np.percentile(s,90):.1f}  VaR95={np.percentile(s,95):.1f}")


# ============================================================
# EXCEL EXPORT - Beautifully formatted workbook
# ============================================================
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, NamedStyle
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)
OUTPUT_XLSX = os.path.join(OUTPUT_DIR, "R02_MCS_Results.xlsx")

# ---- Style palette ----
NAVY       = "1F3864"
TEAL       = "2E75B6"
LIGHT_BLUE = "D9E1F2"
SOFT_GREY  = "F2F2F2"
ACCENT_GLD = "BF8F00"
RED_RISK   = "C00000"
GREEN_OK   = "548235"
WHITE      = "FFFFFF"

thin = Side(border_style="thin", color="B4B4B4")
medium = Side(border_style="medium", color=NAVY)
BORDER_ALL = Border(left=thin, right=thin, top=thin, bottom=thin)
BORDER_HDR = Border(left=thin, right=thin, top=medium, bottom=medium)

FONT_TITLE   = Font(name="Calibri", size=18, bold=True, color=WHITE)
FONT_SECTION = Font(name="Calibri", size=12, bold=True, color=WHITE)
FONT_HEADER  = Font(name="Calibri", size=11, bold=True, color=WHITE)
FONT_BODY    = Font(name="Calibri", size=11, color="1F1F1F")
FONT_BODY_B  = Font(name="Calibri", size=11, bold=True, color="1F1F1F")
FONT_METRIC  = Font(name="Calibri", size=11, bold=True, color=NAVY)
FONT_FOOT    = Font(name="Calibri", size=9, italic=True, color="595959")

FILL_TITLE   = PatternFill("solid", fgColor=NAVY)
FILL_SECTION = PatternFill("solid", fgColor=TEAL)
FILL_HEADER  = PatternFill("solid", fgColor=NAVY)
FILL_ALT     = PatternFill("solid", fgColor=SOFT_GREY)
FILL_BAND    = PatternFill("solid", fgColor=LIGHT_BLUE)
FILL_GOLD    = PatternFill("solid", fgColor="FFF2CC")

CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT   = Alignment(horizontal="left",   vertical="center", indent=1)
RIGHT  = Alignment(horizontal="right",  vertical="center", indent=1)

def title_row(ws, row, text, ncols):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    c = ws.cell(row=row, column=1, value=text)
    c.font, c.fill, c.alignment = FONT_TITLE, FILL_TITLE, CENTER
    ws.row_dimensions[row].height = 32

def section_row(ws, row, text, ncols):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    c = ws.cell(row=row, column=1, value=text)
    c.font, c.fill, c.alignment = FONT_SECTION, FILL_SECTION, CENTER
    ws.row_dimensions[row].height = 22

def header_cells(ws, row, headers):
    for j, h in enumerate(headers, start=1):
        c = ws.cell(row=row, column=j, value=h)
        c.font, c.fill, c.alignment, c.border = FONT_HEADER, FILL_HEADER, CENTER, BORDER_HDR
    ws.row_dimensions[row].height = 24

def write_kv_table(ws, start_row, rows, fmt_value=None):
    """rows = list of (label, value, optional_format)"""
    for k, item in enumerate(rows):
        label, value = item[0], item[1]
        nfmt = item[2] if len(item) > 2 else fmt_value
        r = start_row + k
        l = ws.cell(row=r, column=1, value=label)
        v = ws.cell(row=r, column=2, value=value)
        l.font, l.alignment, l.border = FONT_BODY_B, LEFT, BORDER_ALL
        v.font, v.alignment, v.border = FONT_METRIC, RIGHT, BORDER_ALL
        if nfmt:
            v.number_format = nfmt
        if k % 2 == 1:
            l.fill = FILL_ALT
            v.fill = FILL_ALT
    return start_row + len(rows)

def auto_width(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


wb = Workbook()

# ====================== SHEET 1: Executive Summary ======================
ws1 = wb.active
ws1.title = "Executive Summary"
ws1.sheet_view.showGridLines = False
auto_width(ws1, [38, 22, 18, 18, 18, 18])

title_row(ws1, 1, "R02 - Monte Carlo Simulation Results", 6)
ws1.cell(row=2, column=1,
         value=f"Receivables Risk Model  |  Iterations: {N:,}  |  Horizon: {HORIZON} months  |  FX: PKR {FX}/USD").font = FONT_FOOT
ws1.merge_cells(start_row=2, start_column=1, end_row=2, end_column=6)
ws1.cell(row=2, column=1).alignment = CENTER

section_row(ws1, 4, "Core 5-Year Impact Statistics  (USD Million)", 6)
header_cells(ws1, 5, ["Metric", "Value (USD M)", "", "", "", ""])

core_rows = [
    ("Mean (Expected Loss)",   round(mean_5yr, 2), '"USD "#,##0.0" M"'),
    ("Annual Mean (Mean / 5)", round(mean_5yr/5, 2), '"USD "#,##0.0" M"'),
    ("Median (P50)",           round(med_5yr, 2),  '"USD "#,##0.0" M"'),
    ("Standard Deviation",     round(std_5yr, 2),  '"USD "#,##0.0" M"'),
    ("P10 (Optimistic)",       round(p10, 2),      '"USD "#,##0.0" M"'),
    ("P90 (Pessimistic)",      round(p90, 2),      '"USD "#,##0.0" M"'),
    ("VaR 95% (Value at Risk)",round(var95, 2),    '"USD "#,##0.0" M"'),
    ("CVaR 95% (Tail Expected)",round(cvar95, 2),  '"USD "#,##0.0" M"'),
]
next_row = write_kv_table(ws1, 6, core_rows)

# Merge the empty header columns for the kv table
for r in range(6, next_row):
    ws1.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
    ws1.cell(row=r, column=2).alignment = RIGHT

# Risk Component Breakdown
sec_start = next_row + 1
section_row(ws1, sec_start, "Risk Component Decomposition", 6)
header_cells(ws1, sec_start+1, ["Risk Component", "Mean (USD M)", "% of Total", "", "", ""])

comp_rows = [
    ("Opportunity Cost",  np.mean(opp_arr), np.mean(opp_arr)/mean_5yr),
    ("Credit Risk Loss",  np.mean(cr_arr),  np.mean(cr_arr)/mean_5yr),
    ("Financing Premium", np.mean(fp_arr),  np.mean(fp_arr)/mean_5yr),
]
for k, (lbl, val, pct) in enumerate(comp_rows):
    r = sec_start + 2 + k
    ws1.cell(row=r, column=1, value=lbl).font = FONT_BODY_B
    ws1.cell(row=r, column=1).alignment = LEFT
    ws1.cell(row=r, column=2, value=round(val, 2)).number_format = '"USD "#,##0.0" M"'
    ws1.cell(row=r, column=3, value=pct).number_format = '0.0%'
    for col in (1, 2, 3):
        c = ws1.cell(row=r, column=col)
        c.border = BORDER_ALL
        if col != 1:
            c.font = FONT_METRIC
            c.alignment = RIGHT
        if k % 2 == 1:
            c.fill = FILL_ALT
    ws1.merge_cells(start_row=r, start_column=3, end_row=r, end_column=6)
    ws1.cell(row=r, column=3).alignment = RIGHT

# Regime-2 frequency highlight
hl_row = sec_start + 2 + len(comp_rows) + 1
ws1.merge_cells(start_row=hl_row, start_column=1, end_row=hl_row, end_column=6)
hl = ws1.cell(row=hl_row, column=1,
              value=f"Regime-2 (Stress) Frequency: {np.mean(r2_arr):.1f}% of months")
hl.font = Font(name="Calibri", size=12, bold=True, color=WHITE)
hl.fill = PatternFill("solid", fgColor=ACCENT_GLD)
hl.alignment = CENTER
ws1.row_dimensions[hl_row].height = 24

# Footer
foot = ws1.cell(row=hl_row+2, column=1,
                value="Generated by R02_MCS_Clean_Final.py  |  Pakistan Petroleum Limited - Receivables Risk MCS")
foot.font = FONT_FOOT
ws1.merge_cells(start_row=hl_row+2, start_column=1, end_row=hl_row+2, end_column=6)
ws1.cell(row=hl_row+2, column=1).alignment = CENTER

ws1.freeze_panes = "A4"


# ====================== SHEET 2: Yearly Breakdown ======================
ws2 = wb.create_sheet("Yearly Breakdown")
ws2.sheet_view.showGridLines = False
auto_width(ws2, [12, 18, 18, 18, 18, 18])

title_row(ws2, 1, "Year-by-Year Impact Distribution", 6)
section_row(ws2, 3, "Mean Impact per Year + Distribution Percentiles  (USD M)", 6)
header_cells(ws2, 4, ["Year", "Mean", "P10", "Median", "P90", "Std Dev"])

for yr in range(5):
    col = yr_arr[:, yr]
    r = 5 + yr
    vals = [
        f"Year {yr+1}",
        round(float(np.mean(col)), 2),
        round(float(np.percentile(col, 10)), 2),
        round(float(np.median(col)), 2),
        round(float(np.percentile(col, 90)), 2),
        round(float(np.std(col)), 2),
    ]
    for j, v in enumerate(vals, start=1):
        c = ws2.cell(row=r, column=j, value=v)
        c.border = BORDER_ALL
        c.alignment = CENTER if j == 1 else RIGHT
        c.font = FONT_BODY_B if j == 1 else FONT_METRIC
        if j != 1:
            c.number_format = '"USD "#,##0.0" M"'
        if yr % 2 == 1:
            c.fill = FILL_ALT

# Data bar on Mean column to visualize growth
ws2.conditional_formatting.add(
    f"B5:B9",
    DataBarRule(start_type='min', end_type='max', color=TEAL,
                showValue=True, minLength=10, maxLength=90)
)

# Insert a bar chart
chart = BarChart()
chart.type = "col"
chart.style = 11
chart.title = "Mean Annual Impact (USD M)"
chart.y_axis.title = "USD Million"
chart.x_axis.title = "Year"
data = Reference(ws2, min_col=2, min_row=4, max_row=9, max_col=2)
cats = Reference(ws2, min_col=1, min_row=5, max_row=9)
chart.add_data(data, titles_from_data=True)
chart.set_categories(cats)
chart.height = 9
chart.width  = 18
ws2.add_chart(chart, "A12")

ws2.freeze_panes = "A4"


# ====================== SHEET 3: Convergence ======================
ws3 = wb.create_sheet("Convergence")
ws3.sheet_view.showGridLines = False
auto_width(ws3, [14, 18, 18, 18])

title_row(ws3, 1, "MCS Convergence Diagnostics", 4)
section_row(ws3, 3, "Stability of Key Estimators vs. Iteration Count", 4)
header_cells(ws3, 4, ["N (Iterations)", "Mean", "P90", "VaR 95%"])

conv_levels = [100, 500, 1000, 2000, 5000, 10000]
for k, cp in enumerate(conv_levels):
    s = five_yr[:cp]
    r = 5 + k
    vals = [cp, round(float(np.mean(s)), 2), round(float(np.percentile(s, 90)), 2),
            round(float(np.percentile(s, 95)), 2)]
    for j, v in enumerate(vals, start=1):
        c = ws3.cell(row=r, column=j, value=v)
        c.border = BORDER_ALL
        c.alignment = CENTER if j == 1 else RIGHT
        c.font = FONT_BODY_B if j == 1 else FONT_METRIC
        if j == 1:
            c.number_format = '#,##0'
        else:
            c.number_format = '"USD "#,##0.0" M"'
        if k % 2 == 1:
            c.fill = FILL_ALT

# Line chart for convergence
lchart = LineChart()
lchart.title = "Convergence of Mean / P90 / VaR95"
lchart.style = 12
lchart.y_axis.title = "USD Million"
lchart.x_axis.title = "Iteration Count"
data_ref = Reference(ws3, min_col=2, min_row=4, max_row=4+len(conv_levels), max_col=4)
cats_ref = Reference(ws3, min_col=1, min_row=5, max_row=4+len(conv_levels))
lchart.add_data(data_ref, titles_from_data=True)
lchart.set_categories(cats_ref)
lchart.height = 9
lchart.width  = 18
ws3.add_chart(lchart, "A13")

ws3.freeze_panes = "A4"


# ====================== SHEET 4: Distribution (Percentiles) ======================
ws4 = wb.create_sheet("Distribution")
ws4.sheet_view.showGridLines = False
auto_width(ws4, [16, 22])

title_row(ws4, 1, "5-Year Impact Percentile Distribution", 2)
section_row(ws4, 3, "Detailed Percentile Cuts  (USD M)", 2)
header_cells(ws4, 4, ["Percentile", "Value (USD M)"])

pct_list = [1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
for k, p in enumerate(pct_list):
    r = 5 + k
    v = round(float(np.percentile(five_yr, p)), 2)
    a = ws4.cell(row=r, column=1, value=f"P{p:02d}")
    b = ws4.cell(row=r, column=2, value=v)
    a.font, a.alignment, a.border = FONT_BODY_B, CENTER, BORDER_ALL
    b.font, b.alignment, b.border = FONT_METRIC, RIGHT, BORDER_ALL
    b.number_format = '"USD "#,##0.0" M"'
    if k % 2 == 1:
        a.fill = FILL_ALT
        b.fill = FILL_ALT

# Colour scale on values to visualize tail risk
last = 4 + len(pct_list)
ws4.conditional_formatting.add(
    f"B5:B{last}",
    ColorScaleRule(start_type='min', start_color="63BE7B",
                   mid_type='percentile', mid_value=50, mid_color="FFEB84",
                   end_type='max', end_color="F8696B")
)

ws4.freeze_panes = "A4"


# ====================== SHEET 5: Raw Iterations ======================
ws5 = wb.create_sheet("Raw Iterations")
ws5.sheet_view.showGridLines = False
auto_width(ws5, [12, 16, 16, 16, 16, 14, 14, 14, 14, 14])

title_row(ws5, 1, "Raw Monte Carlo Iteration Data", 10)
section_row(ws5, 3, f"All {N:,} Iterations - Full Detail (USD M)", 10)
header_cells(ws5, 4, ["Iter #", "5-Yr Total", "Opp Cost", "Credit Risk", "Fin Premium",
                       "Year 1", "Year 2", "Year 3", "Year 4", "Year 5"])

for i in range(N):
    r = 5 + i
    row_vals = [i+1, round(float(five_yr[i]), 3), round(float(opp_arr[i]), 3),
                round(float(cr_arr[i]), 3), round(float(fp_arr[i]), 3)]
    row_vals += [round(float(yr_arr[i, y]), 3) for y in range(5)]
    for j, v in enumerate(row_vals, start=1):
        c = ws5.cell(row=r, column=j, value=v)
        c.font = FONT_BODY
        c.alignment = CENTER if j == 1 else RIGHT
        if j == 1:
            c.number_format = '#,##0'
        else:
            c.number_format = '#,##0.000'

ws5.freeze_panes = "B5"


wb.save(OUTPUT_XLSX)
print(f"\nExcel saved -> {OUTPUT_XLSX}")
