
import pandas as pd
from pathlib import Path

coverage = pd.read_csv("output/cashflow_coverage_matrix.csv")

summary = (
    coverage.groupby("company_id")
    .agg(
        total_periods=("year", "count"),
        cashflow_only=("coverage_status",
                       lambda x: (x == "CASHFLOW_ONLY").sum()),
        both_datasets=("coverage_status",
                       lambda x: (x == "BOTH_DATASETS").sum())
    )
    .reset_index()
)

summary["ratio_coverage_pct"] = (
    summary["both_datasets"] / summary["total_periods"] * 100
).round(2)

summary["coverage_status"] = summary["ratio_coverage_pct"].apply(
    lambda x: "COMPLETE" if x == 100
    else "PARTIAL" if x > 0
    else "NO_RATIO_COVERAGE"
)

summary = summary.sort_values(
    ["ratio_coverage_pct", "company_id"]
)

print("\n========== COMPANY-LEVEL COVERAGE ==========")
print(summary.to_string(index=False))

Path("output").mkdir(exist_ok=True)
summary.to_csv(
    "output/cashflow_company_coverage.csv",
    index=False
)

print("\nSaved: output/cashflow_company_coverage.csv")
