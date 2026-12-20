
import pandas as pd

cashflow = pd.read_excel(
    "data/raw/cashflow.xlsx",
    header=1
)

ratios = pd.read_excel(
    "data/raw/financial_ratios.xlsx",
    header=0
)

balance = pd.read_excel(
    "data/raw/balancesheet.xlsx",
    header=1
)

def normalize_company(df):
    df["company_id"] = (
        df["company_id"]
        .astype(str)
        .str.strip()
        .str.upper()
    )
    return df

cashflow = normalize_company(cashflow)
ratios = normalize_company(ratios)
balance = normalize_company(balance)

print("\n========== TVSMOTOR CASH FLOW HISTORY ==========")

print(
    cashflow[
        cashflow["company_id"] == "TVSMOTOR"
    ][
        [
            "id",
            "year",
            "operating_activity",
            "investing_activity",
            "financing_activity",
            "net_cash_flow",
        ]
    ].to_string(index=False)
)

print("\n========== TVSMOTOR FINANCIAL RATIOS ==========")

ratio_columns = [
    "id",
    "year",
    "cash_from_operations_cr",
    "free_cash_flow_cr",
    "capex_cr",
]

print(
    ratios[
        ratios["company_id"] == "TVSMOTOR"
    ][ratio_columns].to_string(index=False)
)

print("\n========== TVSMOTOR BALANCE SHEET ==========")

balance_columns = [
    "id",
    "year",
    "total_assets",
    "other_asset",
    "total_liabilities",
]

print(
    balance[
        balance["company_id"] == "TVSMOTOR"
    ][balance_columns].to_string(index=False)
)
