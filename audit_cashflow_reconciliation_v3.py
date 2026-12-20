
import pandas as pd
import re
from pathlib import Path

# 1. Load datasets
cashflow = pd.read_excel("data/raw/cashflow.xlsx", header=1)
ratios = pd.read_excel("data/raw/financial_ratios.xlsx", header=0)

# 2. Normalize identifiers and periods
def normalize_company(value):
    if pd.isna(value):
        return None
    return str(value).strip().upper()


def normalize_period(value):
    if pd.isna(value):
        return None

    value = str(value).strip()

    match = re.match(r"^([A-Za-z]{3})[- ](\d{2}|\d{4})$", value)

    if match:
        month, year = match.groups()

        if len(year) == 2:
            number = int(year)
            year = str(2000 + number if number <= 69 else 1900 + number)

        return f"{month.title()} {year}"

    return value


for df in [cashflow, ratios]:
    df["company_id"] = df["company_id"].apply(normalize_company)
    df["normalized_year"] = df["year"].apply(normalize_period)

# 3. Compare corresponding company-year records
audit_records = []

for _, cf in cashflow.iterrows():

    matching = ratios[
        (ratios["company_id"] == cf["company_id"])
        & (ratios["normalized_year"] == cf["normalized_year"])
    ]

    if matching.empty:
        audit_records.append({
            "company_id": cf["company_id"],
            "year": cf["year"],
            "cashflow_id": cf["id"],
            "ratio_id": None,
            "pair_status": "NO_RATIO_RECORD"
        })
        continue

    for _, ratio in matching.iterrows():

        values = [
            cf["operating_activity"],
            cf["investing_activity"],
            ratio["cash_from_operations_cr"],
            ratio["free_cash_flow_cr"],
            ratio["capex_cr"]
        ]

        if any(pd.isna(value) for value in values):
            pair_status = "MISSING_SOURCE_VALUES"
            cfo_match = fcf_match = capex_match = None

        else:
            cfo_match = abs(
                cf["operating_activity"]
                - ratio["cash_from_operations_cr"]
            ) <= 1.0

            fcf_match = abs(
                cf["operating_activity"]
                + cf["investing_activity"]
                - ratio["free_cash_flow_cr"]
            ) <= 1.0

            capex_match = abs(
                abs(cf["investing_activity"])
                - ratio["capex_cr"]
            ) <= 1.0

            pair_status = (
                "MATCHED"
                if cfo_match and fcf_match and capex_match
                else "VALUE_MISMATCH"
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
            "calculated_fcf": (
                cf["operating_activity"] + cf["investing_activity"]
                if pd.notna(cf["operating_activity"])
                and pd.notna(cf["investing_activity"])
                else None
            ),
            "ratio_fcf": ratio["free_cash_flow_cr"],
            "cfo_match": cfo_match,
            "fcf_match": fcf_match,
            "capex_match": capex_match,
            "pair_status": pair_status
        })

audit = pd.DataFrame(audit_records)

# 4. Summarize at company-year level
summary_records = []

for (company, year), group in audit.groupby(
    ["company_id", "year"], dropna=False
):

    matched = (group["pair_status"] == "MATCHED").sum()
    mismatch = (group["pair_status"] == "VALUE_MISMATCH").sum()
    missing = (group["pair_status"] == "MISSING_SOURCE_VALUES").sum()
    no_ratio = (group["pair_status"] == "NO_RATIO_RECORD").sum()

    if matched > 1:
        status = "MULTIPLE_VALID_MATCHES"
    elif matched == 1:
        status = "MATCHED"
    elif mismatch > 0:
        status = "VALUE_MISMATCH"
    elif missing > 0:
        status = "MISSING_SOURCE_VALUES"
    else:
        status = "NO_RATIO_RECORD"

    summary_records.append({
        "company_id": company,
        "year": year,
        "combinations_checked": len(group),
        "valid_matches": matched,
        "mismatches": mismatch,
        "missing_comparisons": missing,
        "no_ratio_records": no_ratio,
        "group_status": status
    })

summary = pd.DataFrame(summary_records)

# 5. Print results
print("\n========== V3 PAIR-LEVEL RESULTS ==========")
print(audit["pair_status"].value_counts())

print("\n========== V3 COMPANY-YEAR RESULTS ==========")
print(summary["group_status"].value_counts())

for status in [
    "VALUE_MISMATCH",
    "MISSING_SOURCE_VALUES",
    "NO_RATIO_RECORD",
    "MULTIPLE_VALID_MATCHES"
]:
    print(f"\n========== {status} ==========")
    print(
        summary[summary["group_status"] == status]
        .to_string(index=False)
    )

# 6. Export reports
output = Path("output")
output.mkdir(exist_ok=True)

audit.to_csv(output / "cashflow_pair_audit_v3.csv", index=False)
summary.to_csv(output / "cashflow_group_summary_v3.csv", index=False)

print("\nV3 reports saved successfully.")
