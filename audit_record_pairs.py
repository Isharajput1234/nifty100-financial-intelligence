
from pathlib import Path
import pandas as pd

RAW = Path("data/raw")

cash = pd.read_excel(RAW / "cashflow.xlsx", header=1)
ratios = pd.read_excel(RAW / "financial_ratios.xlsx", header=0)

keys = ["company_id", "year"]

cash["company_id"] = cash["company_id"].str.strip().str.upper()
ratios["company_id"] = ratios["company_id"].str.strip().str.upper()

results = []

for key, cf_group in cash.groupby(keys):

    ratio_group = ratios[
        (ratios["company_id"] == key[0]) &
        (ratios["year"] == key[1])
    ]

    if ratio_group.empty:
        continue

    matched_pairs = []

    for _, cf in cf_group.iterrows():
        for _, ratio in ratio_group.iterrows():

            cfo_match = (
                cf["operating_activity"] ==
                ratio["cash_from_operations_cr"]
            )

            fcf = cf["operating_activity"] + cf["investing_activity"]

            fcf_match = (
                pd.notna(ratio["free_cash_flow_cr"]) and
                round(fcf, 2) == round(ratio["free_cash_flow_cr"], 2)
            )

            capex_match = (
                pd.notna(ratio["capex_cr"]) and
                round(abs(cf["investing_activity"]), 2) ==
                round(ratio["capex_cr"], 2)
            )

            if cfo_match and fcf_match and capex_match:
                matched_pairs.append(
                    (cf["id"], ratio["id"])
                )

    results.append({
        "company_id": key[0],
        "year": key[1],
        "cash_rows": len(cf_group),
        "ratio_rows": len(ratio_group),
        "matching_pairs": len(matched_pairs),
        "pairs": matched_pairs
    })

audit = pd.DataFrame(results)

print("\n========== RECORD PAIR AUDIT ==========")

print("Company-year groups checked:", len(audit))
print("Groups with matching pairs:",
      (audit["matching_pairs"] > 0).sum())
print("Groups with no matching pairs:",
      (audit["matching_pairs"] == 0).sum())

print("\nTotal matching pairs:", audit["matching_pairs"].sum())

print("\nGroups with multiple records:")
print(
    audit[
        (audit["cash_rows"] > 1) |
        (audit["ratio_rows"] > 1)
    ].to_string(index=False)
)

audit.to_csv(
    "output/record_pair_audit.csv",
    index=False
)

print("\nAudit saved to output/record_pair_audit.csv")
