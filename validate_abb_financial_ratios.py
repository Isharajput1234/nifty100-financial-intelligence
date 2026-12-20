
from pathlib import Path
import pandas as pd

# ==========================================
# 1. LOAD DATASETS
# ==========================================

RAW = Path("data/raw")

pnl = pd.read_excel(
    RAW / "profitandloss.xlsx",
    header=1
)

bs = pd.read_excel(
    RAW / "balancesheet.xlsx",
    header=1
)

ratios = pd.read_excel(
    RAW / "financial_ratios.xlsx",
    header=0
)

# ==========================================
# 2. NORMALIZE COMPANY IDs
# ==========================================

for df in [pnl, bs, ratios]:
    df["company_id"] = (
        df["company_id"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

# ==========================================
# 3. FILTER ABB RECORDS
# ==========================================

pnl = pnl[
    pnl["company_id"] == "ABB"
].copy()

bs = bs[
    bs["company_id"] == "ABB"
].copy()

ratios = ratios[
    ratios["company_id"] == "ABB"
].copy()

# ==========================================
# 4. MERGE FINANCIAL DATA
# ==========================================

merged = ratios.merge(
    pnl,
    on=["company_id", "year"],
    how="inner",
    suffixes=("_ratio", "_pnl")
)

merged = merged.merge(
    bs,
    on=["company_id", "year"],
    how="inner",
    suffixes=("", "_bs")
)

if merged.empty:
    raise ValueError(
        "No matching ABB records found across datasets."
    )

# ==========================================
# 5. CALCULATE FINANCIAL RATIOS
# ==========================================

merged["calculated_npm"] = (
    merged["net_profit"] /
    merged["sales"] * 100
)

merged["calculated_opm"] = (
    merged["operating_profit"] /
    merged["sales"] * 100
)

merged["calculated_eps"] = (
    merged["eps"]
)

# ==========================================
# 6. VALIDATION COMPARISON
# ==========================================

merged["npm_match"] = (
    merged["net_profit_margin_pct"].round(2)
    == merged["calculated_npm"].round(2)
)

merged["opm_match_rounded"] = (
    merged["operating_profit_margin_pct"].round(0)
    == merged["calculated_opm"].round(0)
)

merged["opm_difference"] = (
    merged["operating_profit_margin_pct"]
    - merged["calculated_opm"]
).abs()

merged["opm_match_tolerance"] = (
    merged["opm_difference"] <= 0.5
)

merged["eps_match"] = (
    merged["earnings_per_share"].round(2)
    == merged["calculated_eps"].round(2)
)

# ==========================================
# 7. DISPLAY DETAILED RESULTS
# ==========================================

print("\n========== ABB RATIO VALIDATION ==========")

columns = [
    "id_ratio",
    "year",
    "net_profit_margin_pct",
    "calculated_npm",
    "npm_match",
    "operating_profit_margin_pct",
    "calculated_opm",
    "opm_match_rounded",
    "opm_difference",
    "earnings_per_share",
    "calculated_eps",
    "eps_match"
]

print(
    merged[columns]
    .round(2)
    .to_string(index=False)
)

# ==========================================
# 8. VALIDATION SUMMARY
# ==========================================

total = len(merged)

npm_matches = merged["npm_match"].sum()

opm_rounded_matches = (
    merged["opm_match_rounded"].sum()
)

opm_tolerance_matches = (
    merged["opm_match_tolerance"].sum()
)

eps_matches = merged["eps_match"].sum()

print("\n========== VALIDATION SUMMARY ==========")

print(f"Total records checked: {total}")

print(
    f"\nNPM exact matches: "
    f"{npm_matches}/{total}"
)

print(
    f"OPM matches after whole-number rounding: "
    f"{opm_rounded_matches}/{total}"
)

print(
    f"OPM matches within 0.5 percentage points: "
    f"{opm_tolerance_matches}/{total}"
)

print(
    f"EPS exact matches: "
    f"{eps_matches}/{total}"
)

# ==========================================
# 9. FINAL VALIDATION STATUS
# ==========================================

print("\n========== FINAL STATUS ==========")

if npm_matches == total:
    print("NPM: PASSED")
else:
    print("NPM: FAILED")

if opm_rounded_matches == total:
    print("OPM: PASSED (rounded)")
else:
    print("OPM: NEEDS INVESTIGATION")

if eps_matches == total:
    print("EPS: PASSED")
else:
    print("EPS: FAILED")

# ==========================================
# 10. EXPORT VALIDATION REPORT
# ==========================================

output = Path("output")
output.mkdir(exist_ok=True)

merged.to_csv(
    output / "abb_ratio_validation.csv",
    index=False
)

print(
    "\nValidation report saved to:"
    " output/abb_ratio_validation.csv"
)
