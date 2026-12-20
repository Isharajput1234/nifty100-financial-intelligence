
import pandas as pd

cashflow = pd.read_excel(
    "data/raw/cashflow.xlsx",
    header=1
)

cashflow["company_id"] = (
    cashflow["company_id"]
    .astype(str)
    .str.strip()
    .str.upper()
)

cashflow["calculated_net_cash_flow"] = (
    cashflow["operating_activity"]
    + cashflow["investing_activity"]
    + cashflow["financing_activity"]
)

cashflow["difference"] = (
    cashflow["net_cash_flow"]
    - cashflow["calculated_net_cash_flow"]
)

# Same tolerance used in the earlier audit
failures = cashflow[
    cashflow["difference"].abs() > 1.0
].copy()

print("\n========== CASH FLOW FORMULA FAILURES ==========")

if failures.empty:
    print("No failures found using tolerance of 1 crore.")
else:
    print(
        failures[
            [
                "id",
                "company_id",
                "year",
                "operating_activity",
                "investing_activity",
                "financing_activity",
                "net_cash_flow",
                "calculated_net_cash_flow",
                "difference",
            ]
        ].to_string(index=False)
    )

print("\nTotal failures:", len(failures))
