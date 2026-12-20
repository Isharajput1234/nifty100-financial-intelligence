
import pandas as pd

files = {
    "balancesheet": ("balancesheet.xlsx", 1),
    "cashflow": ("cashflow.xlsx", 1),
    "documents": ("documents.xlsx", 1),
    "profitandloss": ("profitandloss.xlsx", 1),
    "financial_ratios": ("financial_ratios.xlsx", 0),
    "market_cap": ("market_cap.xlsx", 0),
    "stock_prices": ("stock_prices.xlsx", 0),
    "sectors": ("sectors.xlsx", 0),
}

exceptions = [
    "AGTL", "ATGL", "ULTRACEMCO", "UNIONBANK",
    "UNITDSPR", "VBL", "VEDL", "WIPRO",
    "ZOMATO", "ZYDUSLIFE"
]

results = []

for dataset, (filename, header) in files.items():
    df = pd.read_excel(f"data/raw/{filename}", header=header)

    if "company_id" not in df.columns:
        continue

    df["company_id"] = (
        df["company_id"].astype(str).str.strip().str.upper()
    )

    period_col = "year" if "year" in df.columns else (
        "date" if "date" in df.columns else None
    )

    for company in exceptions:
        company_df = df[df["company_id"] == company]

        if company_df.empty:
            continue

        periods = (
            sorted(company_df[period_col].dropna().astype(str).unique())
            if period_col else []
        )

        results.append({
            "company_id": company,
            "dataset": dataset,
            "row_count": len(company_df),
            "first_period": periods[0] if periods else None,
            "last_period": periods[-1] if periods else None,
            "unique_periods": len(periods)
        })

result = pd.DataFrame(results)

print("\n========== EXCEPTION COMPANY INVESTIGATION ==========")
print(result.to_string(index=False))

result.to_csv(
    "output/exception_company_investigation.csv",
    index=False
)

print("\nSaved: output/exception_company_investigation.csv")
