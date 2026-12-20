
import pandas as pd
from pathlib import Path

files = {
    "analysis": ("analysis.xlsx", 1),
    "balancesheet": ("balancesheet.xlsx", 1),
    "cashflow": ("cashflow.xlsx", 1),
    "companies": ("companies.xlsx", 1),
    "documents": ("documents.xlsx", 1),
    "financial_ratios": ("financial_ratios.xlsx", 0),
    "market_cap": ("market_cap.xlsx", 0),
    "peer_groups": ("peer_groups.xlsx", 0),
    "profitandloss": ("profitandloss.xlsx", 1),
    "prosandcons": ("prosandcons.xlsx", 1),
    "sectors": ("sectors.xlsx", 0),
    "stock_prices": ("stock_prices.xlsx", 0)
}

company_sets = {}

for name, (filename, header) in files.items():
    df = pd.read_excel(f"data/raw/{filename}", header=header)

    if "company_id" in df.columns:
        column = "company_id"
    elif "id" in df.columns and name == "companies":
        column = "id"
    else:
        continue

    company_sets[name] = set(
        df[column]
        .dropna()
        .astype(str)
        .str.strip()
        .str.upper()
    )

all_companies = sorted(set().union(*company_sets.values()))

records = []

for company in all_companies:
    row = {"company_id": company}

    for source, company_ids in company_sets.items():
        row[source] = company in company_ids

    records.append(row)

result = pd.DataFrame(records)

print("\n========== ALL-SOURCE COMPANY COVERAGE ==========")
print(result.to_string(index=False))

print("\n========== SOURCE COMPANY COUNTS ==========")
for source, company_ids in company_sets.items():
    print(f"{source}: {len(company_ids)}")

Path("output").mkdir(exist_ok=True)
result.to_csv("output/all_source_company_coverage.csv", index=False)

print("\nSaved: output/all_source_company_coverage.csv")
