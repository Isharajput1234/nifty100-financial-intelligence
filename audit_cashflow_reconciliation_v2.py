
import pandas as pd
import re
from pathlib import Path

# ==========================================
# 1. LOAD DATASETS
# ==========================================

cashflow = pd.read_excel(
    "data/raw/cashflow.xlsx",
    header=1
)

ratios = pd.read_excel(
    "data/raw/financial_ratios.xlsx",
    header=0
)

# ==========================================
# 2. NORMALIZE COMPANY IDs
# ==========================================

def normalize_company_id(value):
    if pd.isna(value):
        return None

    return str(value).strip().upper()


# ==========================================
# 3. NORMALIZE FINANCIAL PERIODS
# ==========================================

def normalize_period(value):

    if pd.isna(value):
        return None

    value = str(value).strip()

    match = re.match(
        r"^([A-Za-z]{3})[- ](\d{2}|\d{4})$",
        value
    )

    if match:

        month = match.group(1).title()
        year = match.group(2)

        if len(year) == 2:
            year_num = int(year)
            year = str(
                2000 + year_num if year_num <= 69
                else 1900 + year_num
            )

        return f"{month} {year}"

    return value


for df in [cashflow, ratios]:

    df["company_id"] = df["company_id"].apply(
        normalize_company_id
    )

    df["normalized_year"] = df["year"].apply(
        normalize_period
    )


# ==========================================
# 4. MATCH CASH FLOW WITH FINANCIAL RATIOS
# ==========================================

ratio_columns = [
    "cash_from_operations_cr",
    "free_cash_flow_cr",
    "capex_cr"
]

audit_records = []

for _, cf in cashflow.iterrows():

    matching_ratios = ratios[
        (ratios["company_id"] == cf["company_id"])
        &
        (
            ratios["normalized_year"]
            == cf["normalized_year"]
        )
    ]

    if matching_ratios.empty:

        audit_records.append({
            "company_id": cf["company_id"],
            "year": cf["year"],
            "cashflow_id": cf["id"],
            "ratio_id": None,
            "status": "NO_RATIO_RECORD"
        })

        continue

    for _, ratio in matching_ratios.iterrows():

        cfo_match = (
            abs(
                cf["operating_activity"]
                - ratio["cash_from_operations_cr"]
            ) <= 1.0
        )

        fcf_match = (
            abs(
                ratio["free_cash_flow_cr"]
                - (
                    cf["operating_activity"]
                    + cf["investing_activity"]
                )
            ) <= 1.0
        )

        capex_match = (
            abs(
                abs(cf["investing_activity"])
                - ratio["capex_cr"]
            ) <= 1.0
        )

        all_match = (
            cfo_match
            and fcf_match
            and capex_match
        )

        audit_records.append({

            "company_id": cf["company_id"],
            "year": cf["year"],

            "cashflow_id": cf["id"],
            "ratio_id": ratio["id"],

            "cashflow_cfo": cf["operating_activity"],
            "ratio_cfo": ratio["cash_from_operations_cr"],

            "cashflow_investing": cf["investing_activity"],
            "ratio_capex": ratio["capex_cr"],

            "cashflow_fcf_calculated": (
                cf["operating_activity"]
                + cf["investing_activity"]
            ),

            "ratio_fcf": ratio["free_cash_flow_cr"],

            "cfo_match": cfo_match,
            "fcf_match": fcf_match,
            "capex_match": capex_match,

            "status": (
                "MATCHED"
                if all_match
                else "VALUE_MISMATCH"
            )
        })


audit = pd.DataFrame(audit_records)

# ==========================================
# 5. COMPANY-YEAR SUMMARY
# ==========================================

summary_records = []

for (company, year), group in audit.groupby(
    ["company_id", "year"],
    dropna=False
):

    matched_count = (
        group["status"] == "MATCHED"
    ).sum()

    mismatch_count = (
        group["status"] == "VALUE_MISMATCH"
    ).sum()

    no_ratio_count = (
        group["status"] == "NO_RATIO_RECORD"
    ).sum()

    if matched_count > 1:
        group_status = "MULTIPLE_MATCHES"

    elif matched_count == 1:
        group_status = "MATCHED"

    elif mismatch_count > 0:
        group_status = "VALUE_MISMATCH"

    else:
        group_status = "NO_RATIO_RECORD"

    summary_records.append({

        "company_id": company,
        "year": year,

        "cash_ratio_combinations": len(group),

        "matched_pairs": matched_count,
        "mismatched_pairs": mismatch_count,
        "no_ratio_records": no_ratio_count,

        "group_status": group_status
    })


summary = pd.DataFrame(summary_records)

# ==========================================
# 6. DISPLAY RESULTS
# ==========================================

print("\n========== CASH FLOW RECONCILIATION V2 ==========")

print("\nRecord-level status:")
print(audit["status"].value_counts())

print("\nCompany-year group status:")
print(summary["group_status"].value_counts())

print("\n========== NO RATIO RECORDS ==========")

print(
    summary[
        summary["group_status"] == "NO_RATIO_RECORD"
    ].to_string(index=False)
)

print("\n========== VALUE MISMATCHES ==========")

print(
    audit[
        audit["status"] == "VALUE_MISMATCH"
    ].to_string(index=False)
)

print("\n========== MULTIPLE MATCH GROUPS ==========")

print(
    summary[
        summary["group_status"] == "MULTIPLE_MATCHES"
    ].to_string(index=False)
)

# ==========================================
# 7. EXPORT REPORTS
# ==========================================

output_dir = Path("output")
output_dir.mkdir(exist_ok=True)

audit.to_csv(
    output_dir / "cashflow_reconciliation_v2.csv",
    index=False
)

summary.to_csv(
    output_dir / "cashflow_group_summary_v2.csv",
    index=False
)

print("\n========== FILES SAVED ==========")

print("output/cashflow_reconciliation_v2.csv")
print("output/cashflow_group_summary_v2.csv")

print("\nReconciliation V2 completed.")
