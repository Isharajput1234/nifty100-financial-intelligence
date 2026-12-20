
import pandas as pd

cashflow = pd.read_excel("data/raw/cashflow.xlsx", header=1)
ratios = pd.read_excel("data/raw/financial_ratios.xlsx", header=0)
companies = pd.read_excel("data/raw/companies.xlsx", header=1)

def normalize_ids(df, column):
    return set(
        df[column]
        .dropna()
        .astype(str)
        .str.strip()
        .str.upper()
    )

cash_ids = normalize_ids(cashflow, "company_id")
ratio_ids = normalize_ids(ratios, "company_id")
master_ids = normalize_ids(companies, "id")

all_ids = cash_ids | ratio_ids | master_ids

records = []

for company in sorted(all_ids):
    records.append({
        "company_id": company,
        "in_cashflow": company in cash_ids,
        "in_ratios": company in ratio_ids,
        "in_companies_master": company in master_ids
    })

result = pd.DataFrame(records)

print("\n========== COMPANY ID COVERAGE ==========")
print(result.to_string(index=False))

print("\n========== SUMMARY ==========")
print("Cash Flow companies:", len(cash_ids))
print("Financial Ratios companies:", len(ratio_ids))
print("Companies master:", len(master_ids))

print("\nCash Flow but NOT Ratios:")
print(sorted(cash_ids - ratio_ids))

print("\nRatios but NOT Cash Flow:")
print(sorted(ratio_ids - cash_ids))

print("\nCash Flow but NOT Companies Master:")
print(sorted(cash_ids - master_ids))

print("\nRatios but NOT Companies Master:")
print(sorted(ratio_ids - master_ids))

result.to_csv(
    "output/company_id_coverage_audit.csv",
    index=False
)

print("\nSaved: output/company_id_coverage_audit.csv")
