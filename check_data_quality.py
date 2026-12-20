
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")

HEADER_CONFIG = {
    "companies.xlsx": 1,
    "analysis.xlsx": 1,
    "balancesheet.xlsx": 1,
    "cashflow.xlsx": 1,
    "documents.xlsx": 1,
    "profitandloss.xlsx": 1,
    "prosandcons.xlsx": 1,
    "financial_ratios.xlsx": 0,
    "market_cap.xlsx": 0,
    "peer_groups.xlsx": 0,
    "sectors.xlsx": 0,
    "stock_prices.xlsx": 0,
}

data = {}

# Load datasets
for filename, header in HEADER_CONFIG.items():
    data[filename] = pd.read_excel(
        RAW_DIR / filename,
        header=header
    )

# 1. Company ID mismatch
master_ids = set(
    data["companies.xlsx"]["id"]
    .dropna()
    .astype(str).str.strip().str.upper()
)

print("\n========== UNMATCHED COMPANY IDS ==========")

for filename, df in data.items():

    if "company_id" not in df.columns:
        continue

    ids = set(
        df["company_id"]
        .dropna()
        .astype(str).str.strip().str.upper()
    )

    unmatched = sorted(ids - master_ids)

    if unmatched:
        print(f"\n{filename}: {len(unmatched)} unmatched")
        print(unmatched)

# 2. Duplicate business keys
print("\n========== DUPLICATE BUSINESS KEYS ==========")

business_keys = {
    "profitandloss.xlsx": ["company_id", "year"],
    "balancesheet.xlsx": ["company_id", "year"],
    "cashflow.xlsx": ["company_id", "year"],
    "financial_ratios.xlsx": ["company_id", "year"],
    "market_cap.xlsx": ["company_id", "year"],
    "stock_prices.xlsx": ["company_id", "date"],
    "sectors.xlsx": ["company_id"],
}

for filename, keys in business_keys.items():

    df = data[filename]

    duplicates = df[df.duplicated(subset=keys, keep=False)]

    print(f"\n{filename}")
    print("Duplicate business-key rows:", len(duplicates))

    if not duplicates.empty:
        print(duplicates[keys].head(10).to_string(index=False))

# 3. Missing values by column
print("\n========== MISSING VALUES BY COLUMN ==========")

for filename, df in data.items():

    missing = df.isnull().sum()
    missing = missing[missing > 0]

    if not missing.empty:
        print(f"\n{filename}")
        print(missing.to_string())

print("\n========== QUALITY CHECK COMPLETE ==========")
