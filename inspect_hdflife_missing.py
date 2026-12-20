
import pandas as pd

cashflow = pd.read_excel(
    "data/raw/cashflow.xlsx",
    header=1
)

ratios = pd.read_excel(
    "data/raw/financial_ratios.xlsx",
    header=0
)

for df in [cashflow, ratios]:
    df["company_id"] = (
        df["company_id"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

print("\n========== HDFCLIFE CASH FLOW ==========")

print(
    cashflow[
        cashflow["company_id"] == "HDFCLIFE"
    ].to_string(index=False)
)

print("\n========== HDFCLIFE FINANCIAL RATIOS ==========")

print(
    ratios[
        ratios["company_id"] == "HDFCLIFE"
    ].to_string(index=False)
)

print("\n========== MISSING VALUES IN HDFCLIFE RATIOS ==========")

hdfc_ratios = ratios[
    ratios["company_id"] == "HDFCLIFE"
]

print(
    hdfc_ratios.isna().sum()
)
