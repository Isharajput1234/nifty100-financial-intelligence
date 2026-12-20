
from pathlib import Path
import pandas as pd

# ==========================================
# 1. LOAD DATA
# ==========================================

RAW = Path("data/raw")
OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)

cash = pd.read_excel(
    RAW / "cashflow.xlsx",
    header=1
)

ratios = pd.read_excel(
    RAW / "financial_ratios.xlsx",
    header=0
)

# ==========================================
# 2. NORMALIZE DATA
# ==========================================

for df in [cash, ratios]:
    df["company_id"] = (
        df["company_id"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

# ABB only for this investigation
cash = cash[
    cash["company_id"] == "ABB"
].copy()

ratios = ratios[
    ratios["company_id"] == "ABB"
].copy()

# ==========================================
# 3. VALIDATE CASH FLOW FORMULA
# ==========================================

cash["calculated_net_cash_flow"] = (
    cash["operating_activity"]
    + cash["investing_activity"]
    + cash["financing_activity"]
)

cash["net_cash_difference"] = (
    cash["net_cash_flow"]
    - cash["calculated_net_cash_flow"]
).abs()

cash["net_cash_match"] = (
    cash["net_cash_difference"] <= 1.0
)

# ==========================================
# 4. MATCH CASH FLOW WITH RATIOS
# ==========================================

results = []

for _, cf in cash.iterrows():

    matching_ratios = ratios[
        ratios["year"] == cf["year"]
    ]

    for _, ratio in matching_ratios.iterrows():

        calculated_fcf = (
            cf["operating_activity"]
            + cf["investing_activity"]
        )

        calculated_capex = abs(
            cf["investing_activity"]
        )

        cfo_match = (
            cf["operating_activity"]
            == ratio["cash_from_operations_cr"]
        )

        fcf_match = (
            abs(
                calculated_fcf
                - ratio["free_cash_flow_cr"]
            ) <= 0.01
        )

        capex_match = (
            abs(
                calculated_capex
                - ratio["capex_cr"]
            ) <= 0.01
        )

        results.append({
            "year": cf["year"],
            "cash_id": cf["id"],
            "ratio_id": ratio["id"],

            "operating_activity":
                cf["operating_activity"],

            "investing_activity":
                cf["investing_activity"],

            "financing_activity":
                cf["financing_activity"],

            "reported_net_cash_flow":
                cf["net_cash_flow"],

            "calculated_net_cash_flow":
                cf["calculated_net_cash_flow"],

            "net_cash_match":
                cf["net_cash_match"],

            "calculated_fcf":
                calculated_fcf,

            "reported_fcf":
                ratio["free_cash_flow_cr"],

            "calculated_capex":
                calculated_capex,

            "reported_capex":
                ratio["capex_cr"],

            "cfo_match": cfo_match,
            "fcf_match": fcf_match,
            "capex_match": capex_match,

            "all_ratio_checks_pass":
                cfo_match and fcf_match and capex_match
        })

audit = pd.DataFrame(results)

# ==========================================
# 5. CASH FLOW SUMMARY
# ==========================================

print("\n========== ABB CASH FLOW VALIDATION ==========")

print("\nCash Flow records:", len(cash))

print(
    "Net cash flow formula matches:",
    cash["net_cash_match"].sum(),
    "/",
    len(cash)
)

print(
    "Net cash flow formula mismatches:",
    (~cash["net_cash_match"]).sum(),
    "/",
    len(cash)
)

# ==========================================
# 6. RATIO RECONCILIATION SUMMARY
# ==========================================

print("\n========== RATIO RECONCILIATION ==========")

print("Record combinations checked:", len(audit))

print(
    "CFO matches:",
    audit["cfo_match"].sum(),
    "/",
    len(audit)
)

print(
    "FCF matches:",
    audit["fcf_match"].sum(),
    "/",
    len(audit)
)

print(
    "CapEx matches:",
    audit["capex_match"].sum(),
    "/",
    len(audit)
)

print(
    "All three ratio checks pass:",
    audit["all_ratio_checks_pass"].sum(),
    "/",
    len(audit)
)

# ==========================================
# 7. DISPLAY DETAILED RECORDS
# ==========================================

print("\n========== DETAILED RESULTS ==========")

print(
    audit.to_string(index=False)
)

# ==========================================
# 8. EXPORT REPORTS
# ==========================================

cash.to_csv(
    OUTPUT / "abb_cashflow_formula_audit.csv",
    index=False
)

audit.to_csv(
    OUTPUT / "abb_cashflow_ratio_reconciliation.csv",
    index=False
)

print("\n========== REPORTS SAVED ==========")

print("output/abb_cashflow_formula_audit.csv")
print("output/abb_cashflow_ratio_reconciliation.csv")

print("\nABB Cash Flow investigation completed.")
