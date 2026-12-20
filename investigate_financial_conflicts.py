
from pathlib import Path
import pandas as pd

RAW = Path("data/raw")

cash = pd.read_excel(RAW / "cashflow.xlsx", header=1)
ratios = pd.read_excel(RAW / "financial_ratios.xlsx", header=0)
pl = pd.read_excel(RAW / "profitandloss.xlsx", header=1)

# Inspect ABB records for selected years
years = ["Mar 2014", "Mar 2015", "Mar 2016"]

for year in years:

    print("\n" + "=" * 70)
    print(f"ABB - {year}")
    print("=" * 70)

    print("\nCASH FLOW RECORDS")

    cf = cash[
        (cash["company_id"] == "ABB") &
        (cash["year"] == year)
    ]

    print(cf.to_string(index=False))

    print("\nFINANCIAL RATIO RECORDS")

    fr = ratios[
        (ratios["company_id"] == "ABB") &
        (ratios["year"] == year)
    ]

    print(fr.to_string(index=False))

    print("\nPROFIT & LOSS RECORDS")

    pnl = pl[
        (pl["company_id"] == "ABB") &
        (pl["year"] == year)
    ]

    print(pnl.to_string(index=False))

print("\n========== INVESTIGATION COMPLETE ==========")
