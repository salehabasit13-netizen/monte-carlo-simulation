# ============================================================
# R03 MONTE CARLO SIMULATION — 10,000 ITERATIONS
# Pakistan Petroleum Limited — Regulatory & Gas Price Risk
# ------------------------------------------------------------
# Sub-Risk 3A: Economic Threshold Model (Stranded NPV)
#   Formula: Stranded NPV = Σ_stranded [NPV(P_min) − NPV(WHP)]
#            NPV diff = Reserves(MMBoe) × 5.8(MMBTU/BOE) × (P_min − WHP) × 0.35(discount)
#
# Sub-Risk 3B: Windfall Levy Decision Tree
#   Formula: E[Levy] = Σ_j P(Scenario_j) × Impact(Scenario_j)
#            Levy Rate ~ Uniform(5%, 20%)
#
# Total R03 Impact = Stranded NPV (3A) + Levy Impact (3B)
# ============================================================

import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import numpy as np
import pandas as pd

# ── Random Seed for Reproducibility ──────────────────────────
np.random.seed(42)

# ── Model Constants ───────────────────────────────────────────
N               = 10_000   # MCS iterations
BOE_TO_MMBTU    = 5.8      # 1 BOE = 5.8 MMBTU
DISCOUNT_FACTOR = 0.35     # NPV factor for 10-year project at WACC 12%

# ── PPL Portfolio Fields (from Table 4.12 in document) ───────
# Each field: name, reserves (MMBoe), dev_cost (USD M), pmin (USD/MMBTU)
fields = [
    {"name": "Large, near infrastructure",  "reserves": 45, "dev_cost": 80,  "pmin": 2.8},
    {"name": "Medium, moderate distance",   "reserves": 18, "dev_cost": 55,  "pmin": 3.9},
    {"name": "Medium, far from infra",      "reserves": 22, "dev_cost": 120, "pmin": 5.2},
    {"name": "Small, near infrastructure",  "reserves": 8,  "dev_cost": 30,  "pmin": 4.1},
    {"name": "Small, remote",               "reserves": 5,  "dev_cost": 35,  "pmin": 6.0},
    {"name": "Large, offshore",             "reserves": 80, "dev_cost": 400, "pmin": 4.5},
    {"name": "Medium, medium distance",     "reserves": 15, "dev_cost": 60,  "pmin": 3.3},
    {"name": "Small, remote frontier",      "reserves": 4,  "dev_cost": 28,  "pmin": 7.0},
]

# ── Distribution Samplers ─────────────────────────────────────

def triangular(a, b, c, size=1):
    """Triangular distribution: a=min, b=mode, c=max"""
    return np.random.triangular(a, b, c, size=size)

def uniform(low, high, size=1):
    """Uniform distribution"""
    return np.random.uniform(low, high, size=size)


# ============================================================
# MCS ENGINE
# ============================================================

# Storage arrays
stranded_npv_arr   = np.zeros(N)   # 3A impact per iteration (USD M)
levy_impact_arr    = np.zeros(N)   # 3B impact per iteration (USD M)
total_impact_arr   = np.zeros(N)   # Total R03 impact (USD M)
stranded_count_arr = np.zeros(N)   # Number of stranded fields per iteration
whp_arr            = np.zeros(N)   # WHP drawn per iteration

for i in range(N):

    # ── SUB-RISK 3A: Economic Threshold Model ──────────────────

    # Step 1: Draw WHP for this iteration
    #         WHP ~ Triangular(1.5, 3.5, 5.5) USD/MMBTU
    WHP = triangular(1.5, 3.5, 5.5)[0]
    whp_arr[i] = WHP

    iteration_stranded_npv   = 0.0
    iteration_stranded_count = 0

    for field in fields:

        # Step 2: Draw P_min for each field individually
        #         Anchored at the field's documented threshold ±10–15% uncertainty
        #         P_min(field) ~ Triangular(pmin×0.90, pmin, pmin×1.15)
        pmin_sim = triangular(
            field["pmin"] * 0.90,   # min
            field["pmin"],           # mode (document value)
            field["pmin"] * 1.15    # max
        )[0]

        # Step 3: Check stranding condition
        #         Field is stranded if WHP < P_min(field)
        if WHP < pmin_sim:
            iteration_stranded_count += 1

            # Step 4: Calculate Stranded NPV for this field
            #         Stranded NPV = NPV(P_market) − NPV(WHP)
            #         P_market     = pmin_sim (minimum viable price)
            #         NPV diff     = Reserves(MMBoe) × 5.8(MMBTU/BOE) × (P_min − WHP) × 0.35
            npv_loss = (
                field["reserves"]
                * BOE_TO_MMBTU
                * (pmin_sim - WHP)
                * DISCOUNT_FACTOR
            )
            iteration_stranded_npv += npv_loss

    stranded_npv_arr[i]   = iteration_stranded_npv
    stranded_count_arr[i] = iteration_stranded_count

    # ── SUB-RISK 3B: Windfall Levy Decision Tree ───────────────

    # Step 5: Select scenario branch
    #         No levy (45%), Prospective (25%), 1yr retro (15%),
    #         2yr retro (10%), 3yr retro (5%)
    branch = np.random.random()

    if branch < 0.45:
        # No levy imposed
        levy_impact = 0.0

    else:
        # Some levy IS imposed — draw levy rate
        # Levy Rate ~ Uniform(5%, 20%) of excess profit above threshold
        levy_rate = uniform(0.05, 0.20)[0]

        # Oil production exposure (Tal Block)
        oil_prod   = triangular(8_000, 10_000, 12_000)[0]   # bbl/day
        oil_price  = triangular(60, 75, 90)[0]               # USD/bbl
        annual_profit = oil_prod * oil_price * 365 / 1e6     # USD M/yr

        # Determine retroactive years from branch
        if   branch < 0.70:  retro_years = 0   # Prospective only  (25%)
        elif branch < 0.85:  retro_years = 1   # 1yr retroactive   (15%)
        elif branch < 0.95:  retro_years = 2   # 2yr retroactive   (10%)
        else:                retro_years = 3   # 3yr retroactive   (5%)

        # Step 6: Calculate levy impact
        #         Impact = Levy Rate × Annual Profit × (1 + Retroactive Years)
        levy_impact = levy_rate * annual_profit * (1 + retro_years)

    levy_impact_arr[i] = levy_impact

    # ── TOTAL R03 IMPACT ───────────────────────────────────────
    # Total = Stranded NPV (3A) + Levy Impact (3B)
    total_impact_arr[i] = iteration_stranded_npv + levy_impact


# ============================================================
# OUTPUT STATISTICS
# ============================================================

mean_total  = np.mean(total_impact_arr)
p10         = np.percentile(total_impact_arr, 10)
p50         = np.percentile(total_impact_arr, 50)
p90         = np.percentile(total_impact_arr, 90)
var95       = np.percentile(total_impact_arr, 95)

# CVaR95 = average of worst 5% outcomes
cvar95      = total_impact_arr[total_impact_arr >= var95].mean()

mean_3A     = np.mean(stranded_npv_arr)
mean_3B     = np.mean(levy_impact_arr)
mean_sc     = np.mean(stranded_count_arr)
mean_whp    = np.mean(whp_arr)

prob_red    = np.mean(stranded_count_arr >= 4) * 100
prob_amber  = np.mean((stranded_count_arr >= 2) & (stranded_count_arr < 4)) * 100
prob_green  = np.mean(stranded_count_arr <= 1) * 100
prob_levy   = np.mean(levy_impact_arr > 0) * 100

# Percentile distribution table
pct_levels  = [5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]
pct_values  = [round(np.percentile(total_impact_arr, p), 1) for p in pct_levels]

# ── Print Results ─────────────────────────────────────────────
print("\n" + "=" * 50)
print("  R03 MCS RESULTS — 10,000 ITERATIONS")
print("=" * 50)

print("\n── Core Output Statistics ──────────────────")
print(f"  Mean Total Impact   : USD {mean_total:.1f}M")
print(f"  P10  (optimistic)   : USD {p10:.1f}M")
print(f"  P50  (median)       : USD {p50:.1f}M")
print(f"  P90  (pessimistic)  : USD {p90:.1f}M")
print(f"  VaR95               : USD {var95:.1f}M")
print(f"  CVaR95              : USD {cvar95:.1f}M")

print("\n── Sub-Component Means ─────────────────────")
print(f"  3A Stranded NPV     : USD {mean_3A:.1f}M  ({mean_3A/mean_total*100:.0f}% of total)")
print(f"  3B Windfall Levy    : USD {mean_3B:.1f}M   ({mean_3B/mean_total*100:.0f}% of total)")
print(f"  Mean WHP drawn      : USD {mean_whp:.3f}/MMBTU")
print(f"  Mean Stranded Fields: {mean_sc:.1f} of 8")

print("\n── KRI Status ──────────────────────────────")
print(f"  P(RED   >= 4 stranded) : {prob_red:.1f}%")
print(f"  P(AMBER  2-3 stranded) : {prob_amber:.1f}%")
print(f"  P(GREEN <= 1 stranded) : {prob_green:.1f}%")
print(f"  P(Levy imposed)        : {prob_levy:.1f}%")

print("\n── Percentile Distribution (USD M) ─────────")
for pct, val in zip(pct_levels, pct_values):
    print(f"  P{str(pct).zfill(2)}  :  USD {val}M")

print("\n" + "=" * 50)

# ── Save Results to CSV ───────────────────────────────────────
import os
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)
CSV_PATH  = os.path.join(OUTPUT_DIR, "R03_MCS_Results.csv")
XLSX_PATH = os.path.join(OUTPUT_DIR, "R03_MCS_Results.xlsx")

df = pd.DataFrame({
    "Iteration":       range(1, N + 1),
    "WHP_USD_MMBTU":   whp_arr.round(3),
    "Stranded_Count":  stranded_count_arr.astype(int),
    "Stranded_NPV_3A": stranded_npv_arr.round(2),
    "Levy_Impact_3B":  levy_impact_arr.round(2),
    "Total_Impact":    total_impact_arr.round(2),
})
df.to_csv(CSV_PATH, index=False)
print("\nResults saved to: R03_MCS_Results.csv")
print(f"Columns: {list(df.columns)}\n")


# ============================================================
# EXCEL EXPORT - Beautifully formatted workbook
# ============================================================
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.formatting.rule import DataBarRule, ColorScaleRule, CellIsRule

NAVY        = "1F3864"
TEAL        = "2E75B6"
LIGHT_BLUE  = "D9E1F2"
SOFT_GREY   = "F2F2F2"
GOLD        = "FFF2CC"
GOLD_DARK   = "BF8F00"
RED_RISK    = "C00000"
AMBER       = "ED7D31"
GREEN_OK    = "548235"
WHITE       = "FFFFFF"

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

FILL_TITLE   = PatternFill("solid", fgColor=NAVY)
FILL_SECTION = PatternFill("solid", fgColor=TEAL)
FILL_HEADER  = PatternFill("solid", fgColor=NAVY)
FILL_ALT     = PatternFill("solid", fgColor=SOFT_GREY)
FILL_GOLD    = PatternFill("solid", fgColor=GOLD)
FILL_RED     = PatternFill("solid", fgColor="FFC7CE")
FILL_AMBER   = PatternFill("solid", fgColor="FFE699")
FILL_GREEN   = PatternFill("solid", fgColor="C6EFCE")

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

def set_widths(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


wb = Workbook()

# ====================== SHEET 1: Executive Summary ======================
ws1 = wb.active
ws1.title = "Executive Summary"
ws1.sheet_view.showGridLines = False
set_widths(ws1, [38, 22, 18, 18, 18, 18])

title_row(ws1, 1, "R03 - Regulatory & Gas Price Risk MCS", 6)
ws1.merge_cells("A2:F2")
sub = ws1["A2"]
sub.value = f"Pakistan Petroleum Limited  |  Iterations: {N:,}  |  Fields: {len(fields)}  |  Discount Factor: {DISCOUNT_FACTOR}"
sub.font, sub.alignment = FONT_FOOT, CENTER

# Core stats
section_row(ws1, 4, "Core Output Statistics  (USD Million)", 6)
header_cells(ws1, 5, ["Metric", "Value", "", "", "", ""])

core_rows = [
    ("Mean Total Impact",    round(mean_total, 2)),
    ("P10 (Optimistic)",     round(p10, 2)),
    ("P50 (Median)",         round(p50, 2)),
    ("P90 (Pessimistic)",    round(p90, 2)),
    ("VaR 95%",              round(var95, 2)),
    ("CVaR 95% (Tail Mean)", round(cvar95, 2)),
]
for k, (lbl, val) in enumerate(core_rows):
    r = 6 + k
    a = ws1.cell(row=r, column=1, value=lbl)
    b = ws1.cell(row=r, column=2, value=val)
    a.font, a.alignment, a.border = FONT_BODY_B, LEFT, BORDER_ALL
    b.font, b.alignment, b.border = FONT_METRIC, RIGHT, BORDER_ALL
    b.number_format = '"USD "#,##0.0" M"'
    if k % 2 == 1:
        a.fill, b.fill = FILL_ALT, FILL_ALT
    ws1.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
    ws1.cell(row=r, column=2).alignment = RIGHT

# Sub-Component Means
sec2 = 6 + len(core_rows) + 1
section_row(ws1, sec2, "Sub-Component Decomposition", 6)
header_cells(ws1, sec2+1, ["Component", "Mean (USD M)", "% of Total", "", "", ""])

sub_rows = [
    ("3A - Stranded NPV (Economic Threshold)", mean_3A, mean_3A/mean_total),
    ("3B - Windfall Levy (Decision Tree)",     mean_3B, mean_3B/mean_total),
]
for k, (lbl, val, pct) in enumerate(sub_rows):
    r = sec2 + 2 + k
    a = ws1.cell(row=r, column=1, value=lbl)
    b = ws1.cell(row=r, column=2, value=round(val, 2))
    c = ws1.cell(row=r, column=3, value=pct)
    a.font, a.alignment, a.border = FONT_BODY_B, LEFT, BORDER_ALL
    b.font, b.alignment, b.border = FONT_METRIC, RIGHT, BORDER_ALL
    c.font, c.alignment, c.border = FONT_METRIC, RIGHT, BORDER_ALL
    b.number_format = '"USD "#,##0.0" M"'
    c.number_format = '0.0%'
    if k % 2 == 1:
        a.fill, b.fill, c.fill = FILL_ALT, FILL_ALT, FILL_ALT
    ws1.merge_cells(start_row=r, start_column=3, end_row=r, end_column=6)
    ws1.cell(row=r, column=3).alignment = RIGHT

# Drivers row
dr = sec2 + 2 + len(sub_rows) + 1
ws1.merge_cells(start_row=dr, start_column=1, end_row=dr, end_column=6)
drc = ws1.cell(row=dr, column=1,
               value=f"Mean WHP drawn: USD {mean_whp:.3f}/MMBTU   |   Mean Stranded Fields: {mean_sc:.1f} of 8")
drc.font = Font(name="Calibri", size=12, bold=True, color=WHITE)
drc.fill = PatternFill("solid", fgColor=GOLD_DARK)
drc.alignment = CENTER
ws1.row_dimensions[dr].height = 24

# KRI Status Block
kri_r = dr + 2
section_row(ws1, kri_r, "KRI Status (Stranding Risk Bands)", 6)
header_cells(ws1, kri_r+1, ["Band", "Condition", "Probability", "", "", ""])

kri_data = [
    ("RED",   ">= 4 fields stranded", prob_red/100,    FILL_RED),
    ("AMBER", "2-3 fields stranded",  prob_amber/100,  FILL_AMBER),
    ("GREEN", "<= 1 field stranded",  prob_green/100,  FILL_GREEN),
    ("LEVY",  "Windfall levy imposed",prob_levy/100,   FILL_GOLD),
]
for k, (band, cond, pct, fill) in enumerate(kri_data):
    r = kri_r + 2 + k
    a = ws1.cell(row=r, column=1, value=band)
    b = ws1.cell(row=r, column=2, value=cond)
    c = ws1.cell(row=r, column=3, value=pct)
    for cc in (a, b, c):
        cc.border = BORDER_ALL
        cc.fill = fill
    a.font, a.alignment = Font(name="Calibri", size=11, bold=True), CENTER
    b.font, b.alignment = FONT_BODY,   LEFT
    c.font, c.alignment = FONT_METRIC, RIGHT
    c.number_format = '0.0%'
    ws1.merge_cells(start_row=r, start_column=3, end_row=r, end_column=6)
    ws1.cell(row=r, column=3).alignment = RIGHT

# Footer
foot = ws1.cell(row=kri_r+2+len(kri_data)+2, column=1,
                value="Generated by R03_MCS_Code.py  |  Pakistan Petroleum Limited - Regulatory & Gas Price Risk")
foot.font = FONT_FOOT
ws1.merge_cells(start_row=kri_r+2+len(kri_data)+2, start_column=1,
                end_row=kri_r+2+len(kri_data)+2, end_column=6)
ws1.cell(row=kri_r+2+len(kri_data)+2, column=1).alignment = CENTER

ws1.freeze_panes = "A4"


# ====================== SHEET 2: Percentile Distribution ======================
ws2 = wb.create_sheet("Distribution")
ws2.sheet_view.showGridLines = False
set_widths(ws2, [16, 22])

title_row(ws2, 1, "Total Impact - Percentile Distribution", 2)
section_row(ws2, 3, "Percentile Cuts  (USD M)", 2)
header_cells(ws2, 4, ["Percentile", "Value"])

for k, p in enumerate(pct_levels):
    r = 5 + k
    a = ws2.cell(row=r, column=1, value=f"P{str(p).zfill(2)}")
    b = ws2.cell(row=r, column=2, value=pct_values[k])
    a.font, a.alignment, a.border = FONT_BODY_B, CENTER, BORDER_ALL
    b.font, b.alignment, b.border = FONT_METRIC, RIGHT,  BORDER_ALL
    b.number_format = '"USD "#,##0.0" M"'
    if k % 2 == 1:
        a.fill, b.fill = FILL_ALT, FILL_ALT

last = 4 + len(pct_levels)
ws2.conditional_formatting.add(
    f"B5:B{last}",
    ColorScaleRule(start_type='min', start_color="63BE7B",
                   mid_type='percentile', mid_value=50, mid_color="FFEB84",
                   end_type='max', end_color="F8696B")
)

ws2.freeze_panes = "A4"


# ====================== SHEET 3: Field Portfolio ======================
ws3 = wb.create_sheet("Field Portfolio")
ws3.sheet_view.showGridLines = False
set_widths(ws3, [38, 14, 14, 14])

title_row(ws3, 1, "PPL Portfolio - Field Reference Parameters", 4)
section_row(ws3, 3, "Field Metadata (from R03 inputs)", 4)
header_cells(ws3, 4, ["Field", "Reserves (MMBoe)", "Dev Cost (USD M)", "P_min (USD/MMBTU)"])

for k, field in enumerate(fields):
    r = 5 + k
    vals = [field["name"], field["reserves"], field["dev_cost"], field["pmin"]]
    fmts = [None, '#,##0', '"USD "#,##0" M"', '"USD "0.00"/MMBTU"']
    aligns = [LEFT, RIGHT, RIGHT, RIGHT]
    for j, (v, fmt, al) in enumerate(zip(vals, fmts, aligns), start=1):
        c = ws3.cell(row=r, column=j, value=v)
        c.font = FONT_BODY_B if j == 1 else FONT_METRIC
        c.alignment = al
        c.border = BORDER_ALL
        if fmt:
            c.number_format = fmt
        if k % 2 == 1:
            c.fill = FILL_ALT

# Data bars on reserves and pmin
end_r = 4 + len(fields)
ws3.conditional_formatting.add(f"B5:B{end_r}",
    DataBarRule(start_type='min', end_type='max', color=TEAL, showValue=True))
ws3.conditional_formatting.add(f"D5:D{end_r}",
    DataBarRule(start_type='min', end_type='max', color=AMBER, showValue=True))

ws3.freeze_panes = "A5"


# ====================== SHEET 4: Raw Iterations ======================
ws4 = wb.create_sheet("Raw Iterations")
ws4.sheet_view.showGridLines = False
set_widths(ws4, [12, 16, 14, 16, 16, 16])

title_row(ws4, 1, "Raw Monte Carlo Iteration Data", 6)
section_row(ws4, 3, f"All {N:,} Iterations - Full Detail", 6)
header_cells(ws4, 4, ["Iter #", "WHP (USD/MMBTU)", "Stranded Count",
                       "Stranded NPV 3A (USD M)", "Levy Impact 3B (USD M)",
                       "Total Impact (USD M)"])

for i in range(N):
    r = 5 + i
    vals = [i+1, round(float(whp_arr[i]), 3), int(stranded_count_arr[i]),
            round(float(stranded_npv_arr[i]), 3), round(float(levy_impact_arr[i]), 3),
            round(float(total_impact_arr[i]), 3)]
    for j, v in enumerate(vals, start=1):
        c = ws4.cell(row=r, column=j, value=v)
        c.font = FONT_BODY
        c.alignment = CENTER if j in (1, 3) else RIGHT
        if j == 1 or j == 3:
            c.number_format = '#,##0'
        else:
            c.number_format = '#,##0.000'

ws4.freeze_panes = "B5"


wb.save(XLSX_PATH)
print(f"Excel saved -> {XLSX_PATH}")
