
from pathlib import Path
import pandas as pd

RAW = Path("data/raw")

files = {
    "profitandloss": {
        "file": "profitandloss.xlsx",
        "header": 1
    },
    "balancesheet": {
        "file": "balancesheet.xlsx",
        "header": 1
    },
    "cashflow": {
        "file": "cashflow.xlsx",
        "header": 1
    },
    "financial_ratios": {
        "file": "financial_ratios.xlsx",
        "header": 0
    }
}

for name, config in files.items():

    df = pd.read_excel(
        RAW / config["file"],
        header=config["header"]
    )

    df["company_id"] = (
        df["company_id"].str.strip().str.upper()
    )

    duplicate_mask = df.duplicated(
        subset=["company_id", "year"],
        keep=False
    )

    duplicates = df[duplicate_mask].copy()

    value_columns = [
        col for col in df.columns
        if col not in ["id", "company_id", "year"]
    ]

    summary = (
        duplicates.groupby(["company_id", "year"])
        .apply(
            lambda group: pd.Series({
                "record_count": len(group),
                "identical_values": (
                    group[value_columns]
                    .drop_duplicates()
                    .shape[0] == 1
                )
            }),
            include_groups=False
        )
        .reset_index()
    )

    print(f"\n========== {name.upper()} ==========")

    print("Duplicate company-year groups:", len(summary))

    print(
        "Groups with identical financial values:",
        summary["identical_values"].sum()
    )

    print(
        "Groups with different financial values:",
        (~summary["identical_values"]).sum()
    )

    print("\nGroups with different financial values:")

    print(
        summary[
            summary["identical_values"] == False
        ].to_string(index=False)
    )

    output = Path("output")
    output.mkdir(exist_ok=True)

    summary.to_csv(
        output / f"{name}_duplicate_summary.csv",
        index=False
    )

print("\nDuplicate pattern investigation completed.")
