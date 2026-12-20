
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")

FILES = {
    "profitandloss.xlsx": {
        "header": 1,
        "keys": ["company_id", "year"]
    },
    "balancesheet.xlsx": {
        "header": 1,
        "keys": ["company_id", "year"]
    },
    "cashflow.xlsx": {
        "header": 1,
        "keys": ["company_id", "year"]
    },
    "financial_ratios.xlsx": {
        "header": 0,
        "keys": ["company_id", "year"]
    }
}

for filename, config in FILES.items():

    df = pd.read_excel(
        RAW_DIR / filename,
        header=config["header"]
    )

    keys = config["keys"]

    duplicate_rows = df[
        df.duplicated(subset=keys, keep=False)
    ]

    print("\n" + "=" * 75)
    print(f"FILE: {filename}")
    print("=" * 75)

    print("Duplicate groups:",
          duplicate_rows.groupby(keys, dropna=False).ngroups)

    print("Duplicate rows:", len(duplicate_rows))

    if duplicate_rows.empty:
        continue

    # Inspect first 5 duplicate groups
    for group_key, group in list(
        duplicate_rows.groupby(keys, dropna=False)
    )[:5]:

        print("\nDuplicate key:", group_key)
        print("Records in group:", len(group))

        print(group.to_string(index=False))

        # Check if all columns are identical
        print(
            "Exact duplicate records:",
            group.duplicated(keep=False).all()
        )
