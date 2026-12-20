
from pathlib import Path
import pandas as pd

RAW = Path("data/raw")

files = {
    "PROFIT AND LOSS": ("profitandloss.xlsx", 1),
    "BALANCE SHEET": ("balancesheet.xlsx", 1),
    "MARKET CAP": ("market_cap.xlsx", 0),
}

for name, (filename, header) in files.items():

    df = pd.read_excel(
        RAW / filename,
        header=header
    )

    df["company_id"] = (
        df["company_id"].str.strip().str.upper()
    )

    abb = df[df["company_id"] == "ABB"].copy()

    print(f"\n========== {name} ==========")
    print("Total ABB records:", len(abb))
    print("Unique years:", abb["year"].nunique())

    print(
        abb.sort_values(["year", "id"]).to_string(index=False)
    )
