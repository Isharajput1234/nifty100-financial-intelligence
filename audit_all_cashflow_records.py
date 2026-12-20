
from pathlib import Path
import pandas as pd

RAW = Path("data/raw")
OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)

# ==========================================
# 1. LOAD DATA
# ==========================================

cash = pd.read_excel(
    RAW / "cashflow.xlsx",
    header=1
)

ratios = pd.read_excel(
    RAW / "financial_ratios.xlsx",
    header=0
)

# ==========================================
# 2. NORMALIZE
# ==========================================

for df in [cash, ratios]:
    df["company_id"] = (
        df["company_id"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    df["year"] = (
        df["year"]
        .astype(str)
        .str.strip()
    )

# ==========================================
# 3. CASH FLOW FORMULA AUDIT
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

cash["net_cash_status"] = "PASS_EXACT"

cash.loc[
    cash["net_cash_difference"].between(0.000001, 1.0),
    "net_cash_status"
] = "PASS_WITH_TOLERANCE"

cash.loc[
    cash["net_cash_difference"] > 1.0,
    "net_cash_status"
] = "FAIL"

# ==========================================
# 4. MATCH CASH FLOW WITH RATIOS
# ==========================================

results = []

ratio_groups = {
    key: group
    for key, group in ratios.groupby(
        ["company_id", "year"]
    )
}

for _, cf in cash.iterrows():

    key = (
        cf["company_id"],
        cf["year"]
    )

    ratio_group = ratio_groups.get(key)

    if ratio_group is None:
        results.append({
            "company_id": key[0],
            "year": key[1],
            "cash_id": cf["id"],
            "ratio_id": None,
            "cfo_match": False,
            "fcf_match": False,
            "capex_match": False,
            "all_checks_pass": False,
            "status": "NO_RATIO_RECORD"
        })
        continue

    for _, ratio in ratio_group.iterrows():

        calculated_fcf = (
            cf["operating_activity"]
            + cf["investing_activity"]
        )

        calculated_capex = abs(
            cf["investing_activity"]
        )

        cfo_match = (
            pd.notna(ratio["cash_from_operations_cr"])
            and abs(
                cf["operating_activity"]
                - ratio["cash_from_operations_cr"]
            ) <= 0.01
        )

        fcf_match = (
            pd.notna(ratio["free_cash_flow_cr"])
            and abs(
                calculated_fcf
                - ratio["free_cash_flow_cr"]
            ) <= 0.01
        )

        capex_match = (
            pd.notna(ratio["capex_cr"])
            and abs(
                calculated_capex
                - ratio["capex_cr"]
            ) <= 0.01
        )

        all_match = (
            cfo_match and fcf_match and capex_match
        )

        results.append({
            "company_id": key[0],
            "year": key[1],
            "cash_id": cf["id"],
            "ratio_id": ratio["id"],
            "cfo_match": cfo_match,
            "fcf_match": fcf_match,
            "capex_match": capex_match,
            "all_checks_pass": all_match,
            "status": (
                "MATCHED"
                if all_match
                else "NOT_MATCHED"
            )
        })

audit = pd.DataFrame(results)

# ==========================================
# 5. COMPANY-YEAR GROUP SUMMARY
# ==========================================

group_summary = (
    audit.groupby(
        ["company_id", "year"]
    )
    .agg(
        cash_ratio_combinations=("cash_id", "size"),
        matched_pairs=("all_checks_pass", "sum")
    )
    .reset_index()
)

group_summary["group_status"] = "MATCHED"

group_summary.loc[
    group_summary["matched_pairs"] == 0,
    "group_status"
] = "NO_MATCH"

group_summary.loc[
    group_summary["matched_pairs"] > 1,
    "group_status"
] = "MULTIPLE_MATCHES"

# ==========================================
# 6. PRINT SUMMARY
# ==========================================

print("\n========== FULL DATASET CASH FLOW AUDIT ==========")

print("Cash Flow records:", len(cash))
print("Financial Ratio records:", len(ratios))
print("Record combinations checked:", len(audit))

print(
    "\nExact Net Cash Flow matches:",
    (cash["net_cash_status"] == "PASS_EXACT").sum()
)

print(
    "Net Cash Flow matches within tolerance:",
    (cash["net_cash_status"] == "PASS_WITH_TOLERANCE").sum()
)

print(
    "Net Cash Flow failures:",
    (cash["net_cash_status"] == "FAIL").sum()
)

print(
    "\nMatching record pairs:",
    audit["all_checks_pass"].sum()
)

print(
    "Unmatched combinations:",
    (~audit["all_checks_pass"]).sum()
)

print("\n========== COMPANY-YEAR SUMMARY ==========")

print(
    group_summary["group_status"].value_counts()
)

print("\n========== NO MATCH GROUPS ==========")

print(
    group_summary[
        group_summary["group_status"] == "NO_MATCH"
    ].to_string(index=False)
)

print("\n========== MULTIPLE MATCH GROUPS ==========")

print(
    group_summary[
        group_summary["group_status"] == "MULTIPLE_MATCHES"
    ].to_string(index=False)
)

# ==========================================
# 7. EXPORT
# ==========================================

cash.to_csv(
    OUTPUT / "all_cashflow_formula_audit.csv",
    index=False
)

audit.to_csv(
    OUTPUT / "all_cashflow_ratio_pair_audit.csv",
    index=False
)

group_summary.to_csv(
    OUTPUT / "all_cashflow_group_summary.csv",
    index=False
)

print("\n========== FILES SAVED ==========")
print("output/all_cashflow_formula_audit.csv")
print("output/all_cashflow_ratio_pair_audit.csv")
print("output/all_cashflow_group_summary.csv")

print("\nFull Cash Flow audit completed.")
