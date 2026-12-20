
import pandas as pd

cashflow = pd.read_excel(
    "data/raw/cashflow.xlsx", header=1
)

balancesheet = pd.read_excel(
    "data/raw/balancesheet.xlsx", header=1
)

profit_loss = pd.read_excel(
    "data/raw/profitandloss.xlsx", header=1
)

documents = pd.read_excel(
    "data/raw/documents.xlsx", header=1
)

for df in [cashflow, balancesheet, profit_loss, documents]:
    if "company_id" in df.columns:
        df["company_id"] = (
            df["company_id"]
            .astype(str)
            .str.strip()
            .str.upper()
        )

print("\n========== AGTL CASH FLOW ==========")
print(
    cashflow[cashflow["company_id"] == "AGTL"]
    .to_string(index=False)
)

print("\n========== ATGL BALANCE SHEET ==========")
print(
    balancesheet[balancesheet["company_id"] == "ATGL"]
    .to_string(index=False)
)

print("\n========== ATGL PROFIT & LOSS ==========")
print(
    profit_loss[profit_loss["company_id"] == "ATGL"]
    .to_string(index=False)
)

print("\n========== DOCUMENTS COLUMNS ==========")
print(documents.columns.tolist())

print("\n========== ATGL DOCUMENT RECORDS ==========")
print(
    documents[documents["company_id"] == "ATGL"]
    .head(5)
    .to_string(index=False)
)
