
from pathlib import Path
import pandas as pd

RAW = Path("data/raw")

cash = pd.read_excel(RAW / "cashflow.xlsx", header=1)
ratios = pd.read_excel(RAW / "financial_ratios.xlsx", header=0)

merged = cash.merge(
    ratios,
    on=["company_id", "year"],
    how="inner",
    suffixes=("_cash", "_ratio")
)

# Compare matching financial values
merged["cfo_matches"] = (
    merged["operating_activity"] ==
    merged["cash_from_operations_cr"]
)

merged["fcf_calculated"] = (
    merged["operating_activity"] +
    merged["investing_activity"]
)

merged["fcf_matches"] = (
    merged["fcf_calculated"].round(2) ==
    merged["free_cash_flow_cr"].round(2)
)

merged["capex_matches"] = (
    merged["investing_activity"].abs().round(2) ==
    merged["capex_cr"].round(2)
)

print("\n========== CASH FLOW VS RATIOS ==========")

print("Total matched combinations:", len(merged))
print("CFO matches:", merged["cfo_matches"].sum())
print("FCF matches:", merged["fcf_matches"].sum())
print("CapEx matches:", merged["capex_matches"].sum())

print("\n========== ABB EXAMPLE ==========")

abb = merged[
    (merged["company_id"] == "ABB") &
    (merged["year"].isin(["Mar 2014", "Mar 2015", "Mar 2016"]))
]

columns = [
    "company_id",
    "year",
    "id_cash",
    "id_ratio",
    "operating_activity",
    "cash_from_operations_cr",
    "fcf_calculated",
    "free_cash_flow_cr",
    "cfo_matches",
    "fcf_matches",
    "capex_matches"
]

print(abb[columns].to_string(index=False))

print("\n========== COMPARISON COMPLETE ==========")
