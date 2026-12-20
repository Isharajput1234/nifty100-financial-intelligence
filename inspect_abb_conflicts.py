
from pathlib import Path
import pandas as pd

RAW = Path("data/raw")

datasets = {
    "CASH FLOW": {
        "file": "cashflow.xlsx",
        "header": 1
    },
    "FINANCIAL RATIOS": {
        "file": "financial_ratios.xlsx",
        "header": 0
    }
}

for name, config in datasets.items():

    df = pd.read_excel(
        RAW / config["file"],
        header=config["header"]
    )

    df["company_id"] = (
        df["company_id"].str.strip().str.upper()
    )

    abb = df[
        (df["company_id"] == "ABB") &
        (df["year"].isin([
            "Mar 2014", "Mar 2015", "Mar 2016",
            "Mar 2017", "Mar 2018", "Mar 2019",
            "Mar 2020", "Mar 2021", "Mar 2022",
            "Mar 2023", "Mar 2024"
        ]))
    ].sort_values(["year", "id"])

    print(f"\n========== {name} ==========")

    for year, group in abb.groupby("year", sort=False):

        print(f"\n--- {year} ---")

        print(
            group.to_string(index=False)
        )
