
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")

# Correct header row for each Excel file
HEADER_CONFIG = {
    "analysis.xlsx": 1,
    "balancesheet.xlsx": 1,
    "cashflow.xlsx": 1,
    "companies.xlsx": 1,
    "documents.xlsx": 1,
    "profitandloss.xlsx": 1,
    "prosandcons.xlsx": 1,
    "financial_ratios.xlsx": 0,
    "market_cap.xlsx": 0,
    "peer_groups.xlsx": 0,
    "sectors.xlsx": 0,
    "stock_prices.xlsx": 0,
}

datasets = {}

print("\n========== CLEAN DATASET AUDIT ==========\n")

for filename, header_row in HEADER_CONFIG.items():

    path = RAW_DIR / filename

    try:
        df = pd.read_excel(path, header=header_row)
        datasets[filename] = df

        print(f"\nFILE: {filename}")
        print("-" * 50)
        print("Shape:", df.shape)
        print("Columns:", df.columns.tolist())
        print("Missing values:", df.isnull().sum().sum())
        print("Duplicate rows:", df.duplicated().sum())

    except Exception as error:
        print(f"\nERROR in {filename}: {error}")

# Company ID consistency check
print("\n========== COMPANY ID CHECK ==========\n")

company_ids = set(
    datasets["companies.xlsx"]["id"]
    .dropna()
    .astype(str)
    .str.strip()
    .str.upper()
)

for filename, df in datasets.items():

    if "company_id" not in df.columns:
        continue

    ids = set(
        df["company_id"]
        .dropna()
        .astype(str)
        .str.strip()
        .str.upper()
    )

    unmatched = ids - company_ids

    print(f"{filename}")
    print("Unique company IDs:", len(ids))
    print("Unmatched IDs:", len(unmatched))

    if unmatched:
        print("Examples:", list(unmatched)[:10])

print("\n========== AUDIT COMPLETE ==========\n")
