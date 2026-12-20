
import pandas as pd
import re
from pathlib import Path

cashflow = pd.read_excel("data/raw/cashflow.xlsx", header=1)
ratios = pd.read_excel("data/raw/financial_ratios.xlsx", header=0)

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

cash_keys = set(zip(cashflow["company_id"], cashflow["normalized_year"]))
ratio_keys = set(zip(ratios["company_id"], ratios["normalized_year"]))

all_keys = cash_keys | ratio_keys

records = []

for company, year in sorted(all_keys):

    in_cashflow = (company, year) in cash_keys
    in_ratios = (company, year) in ratio_keys

    if in_cashflow and in_ratios:
        status = "BOTH_DATASETS"
    elif in_cashflow:
        status = "CASHFLOW_ONLY"
    else:
        status = "RATIOS_ONLY"

    records.append({
        "company_id": company,
        "year": year,
        "in_cashflow": in_cashflow,
        "in_ratios": in_ratios,
        "coverage_status": status
    })

coverage = pd.DataFrame(records)

print("\n========== DATASET COVERAGE ==========")
print(coverage["coverage_status"].value_counts())

print("\n========== CASHFLOW ONLY ==========")
print(coverage[coverage["coverage_status"] == "CASHFLOW_ONLY"].to_string(index=False))

print("\n========== RATIOS ONLY ==========")
print(coverage[coverage["coverage_status"] == "RATIOS_ONLY"].to_string(index=False))

Path("output").mkdir(exist_ok=True)

coverage.to_csv("output/cashflow_coverage_matrix.csv", index=False)

print("\nSaved: output/cashflow_coverage_matrix.csv")
