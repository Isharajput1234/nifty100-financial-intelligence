
from pathlib import Path
import argparse
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
INPUT_FILE = ROOT / "output" / "financial_kpis.csv"
OUTPUT_DIR = ROOT / "output"
OUTPUT_FILE = OUTPUT_DIR / "nifty100_screener.xlsx"

# Higher values are better; lower values are better.
METRICS = {
    "roe": ("return_on_equity_pct", True),
    "roa": ("return_on_assets_pct", True),
    "opm": ("operating_profit_margin_pct", True),
    "npm": ("net_profit_margin_pct", True),
    "revenue_growth": ("revenue_cagr_3y_pct", True),
    "profit_growth": ("profit_cagr_3y_pct", True),
    "eps_growth": ("eps_cagr_3y_pct", True),
    "cashflow_margin": ("free_cash_flow_margin_pct", True),
    "cash_conversion": ("cfo_to_net_profit", True),
    "interest_coverage": ("interest_coverage", True),
    "debt_equity": ("debt_to_equity", False),
    "debt_assets": ("debt_to_assets", False),
}

PRESETS = {
    "Quality": {
        "roe": 0.25, "roa": 0.15, "opm": 0.20,
        "npm": 0.15, "interest_coverage": 0.15,
        "debt_equity": 0.10,
    },
    "Growth": {
        "revenue_growth": 0.35, "profit_growth": 0.40,
        "eps_growth": 0.25,
    },
    "Profitability": {
        "opm": 0.30, "npm": 0.25, "roe": 0.25, "roa": 0.20,
    },
    "Cash Flow": {
        "cashflow_margin": 0.40, "cash_conversion": 0.35,
        "debt_assets": 0.25,
    },
    "Low Debt": {
        "debt_equity": 0.50, "debt_assets": 0.30,
        "interest_coverage": 0.20,
    },
    "Balanced": {
        "roe": 0.15, "roa": 0.10, "opm": 0.10,
        "revenue_growth": 0.15, "profit_growth": 0.15,
        "cashflow_margin": 0.10, "interest_coverage": 0.10,
        "debt_equity": 0.15,
    },
}


def load_latest_annual():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    df = pd.read_csv(INPUT_FILE)

    required = {
        "company_id", "fiscal_year", "period_type",
        "record_basis", "broad_sector",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    # Use only comparable, unambiguous annual records.
    df = df[
        df["period_type"].astype(str).str.upper().eq("ANNUAL")
        & df["record_basis"].astype(str).str.upper().eq("UNAMBIGUOUS")
    ].copy()

    df["fiscal_year"] = pd.to_numeric(
        df["fiscal_year"], errors="coerce"
    )
    df = df.dropna(subset=["company_id", "fiscal_year"])

    # One latest annual record per company.
    df = (
        df.sort_values(["company_id", "fiscal_year", "period_key"])
        .drop_duplicates(subset=["company_id"], keep="last")
        .reset_index(drop=True)
    )

    if df.empty:
        raise ValueError("No unambiguous annual records found.")

    return df

def calculate_peer_percentiles(df):
    result = df.copy()

    result["broad_sector"] = (
        result["broad_sector"].fillna("Unknown").astype(str).str.strip()
    )

    result["peer_group_size"] = (
        result.groupby("broad_sector")["company_id"].transform("count")
    )

    valid_sector = (
        result["broad_sector"].ne("Unknown")
        & result["broad_sector"].ne("")
        & result["peer_group_size"].ge(3)
    )

    for key, (column, higher_is_better) in METRICS.items():
        if column not in result.columns:
            result[column] = np.nan

        values = pd.to_numeric(result[column], errors="coerce")

        ranks = values.groupby(result["broad_sector"]).rank(
            method="average", pct=True
        ) * 100

        if not higher_is_better:
            ranks = 100 - ranks

        result[f"{key}_percentile"] = ranks.where(
            valid_sector & values.notna()
        )

    return result


def weighted_score(row, weights):
    weighted_sum = 0.0
    available_weight = 0.0

    for metric, weight in weights.items():
        value = row.get(f"{metric}_percentile")

        if pd.notna(value):
            weighted_sum += float(value) * weight
            available_weight += weight

    if available_weight == 0:
        return np.nan

    # Re-normalize when some metrics are unavailable.
    return weighted_sum / available_weight


def build_screener(df):
    result = calculate_peer_percentiles(df)

    for preset, weights in PRESETS.items():
        result[f"{preset.lower().replace(' ', '_')}_score"] = result.apply(
            lambda row: weighted_score(row, weights), axis=1
        )

    score_columns = [
        f"{name.lower().replace(' ', '_')}_score"
        for name in PRESETS
    ]

    result["overall_rank"] = (
        result["balanced_score"].rank(
            ascending=False, method="min"
        )
    )

    result["overall_rank"] = result["overall_rank"].astype("Int64")

    for preset in PRESETS:
        column = f"{preset.lower().replace(' ', '_')}_score"
        result[f"{column}_rank"] = (
            result[column].rank(ascending=False, method="min")
            .astype("Int64")
        )

    result["screening_year"] = result["fiscal_year"].astype("Int64")

    return result, score_columns


def build_radar_data(df):
    metrics = [
        ("roe", "ROE"),
        ("roa", "ROA"),
        ("opm", "Operating Margin"),
        ("npm", "Net Profit Margin"),
        ("revenue_growth", "Revenue Growth"),
        ("profit_growth", "Profit Growth"),
        ("cashflow_margin", "FCF Margin"),
        ("interest_coverage", "Interest Coverage"),
    ]

    rows = []

    for _, company in df.iterrows():
        for key, label in metrics:
            value = company.get(f"{key}_percentile")
            if pd.notna(value):
                rows.append({
                    "company_id": company["company_id"],
                    "sector": company["broad_sector"],
                    "metric": label,
                    "peer_percentile": round(float(value), 2),
                })

    return pd.DataFrame(rows)


def build_peer_rankings(df):
    columns = [
        "company_id", "broad_sector", "screening_year",
        "overall_rank", "balanced_score",
    ]

    available = [c for c in columns if c in df.columns]

    peer = df[available].copy()
    peer = peer.sort_values(
        ["broad_sector", "balanced_score"],
        ascending=[True, False],
        na_position="last",
    )

    peer["sector_rank"] = (
        peer.groupby("broad_sector")["balanced_score"]
        .rank(ascending=False, method="min")
        .astype("Int64")
    )

    return peer


def build_methodology():
    rows = [
        ["Screening universe", "Companies with latest unambiguous annual records"],
        ["Annual record filter", "period_type = ANNUAL and record_basis = UNAMBIGUOUS"],
        ["Company selection", "Latest fiscal year available for each company"],
        ["Peer comparison", "Percentile ranking within broad_sector"],
        ["Score range", "0 to 100; higher score indicates stronger relative performance"],
        ["Missing data", "Unavailable metrics are excluded and remaining weights are renormalized"],
        ["Lower-is-better metrics", "Debt-to-equity and debt-to-assets are reverse ranked"],
        ["Valuation metrics", "Not included because market valuation records are not date-aligned with financial records"],
        ["CAGR", "Uses 3-year CAGR fields from the Ratio Engine"],
        ["Interpretation", "Scores are relative screening indicators, not investment recommendations"],
    ]

    for preset, weights in PRESETS.items():
        rows.append([
            f"{preset} weights",
            "; ".join(f"{metric}: {weight:.0%}" for metric, weight in weights.items()),
        ])

    return pd.DataFrame(rows, columns=["Item", "Description"])


def export_workbook(result, score_columns):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    display_columns = [
        "company_id", "broad_sector", "screening_year",
        "sales_cr", "net_profit_cr",
        "return_on_equity_pct", "return_on_assets_pct",
        "operating_profit_margin_pct", "net_profit_margin_pct",
        "revenue_cagr_3y_pct", "profit_cagr_3y_pct",
        "operating_cash_flow_cr", "free_cash_flow_cr",
        "debt_to_equity", "debt_to_assets",
        "interest_coverage",
        *score_columns,
        "overall_rank",
    ]

    screener = result[
        [c for c in display_columns if c in result.columns]
    ].copy()

    screener = screener.sort_values(
        "overall_rank", na_position="last"
    )

    peer = build_peer_rankings(result)
    radar = build_radar_data(result)
    methodology = build_methodology()

    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
        screener.to_excel(writer, sheet_name="Screener", index=False)
        peer.to_excel(writer, sheet_name="Peer_Rankings", index=False)
        radar.to_excel(writer, sheet_name="Radar_Data", index=False)
        methodology.to_excel(writer, sheet_name="Methodology", index=False)

        for sheet in writer.sheets.values():
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions

            for column_cells in sheet.columns:
                max_length = max(
                    len(str(cell.value)) if cell.value is not None else 0
                    for cell in column_cells
                )
                sheet.column_dimensions[
                    column_cells[0].column_letter
                ].width = min(max(max_length + 2, 12), 35)

    return OUTPUT_FILE


def main():
    parser = argparse.ArgumentParser(
        description="Nifty 100 Financial Intelligence Stock Screener"
    )
    parser.add_argument(
        "--preset",
        choices=list(PRESETS.keys()),
        help="Display the top companies for a specific preset",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Number of companies to display",
    )
    args = parser.parse_args()

    if args.top < 1:
        raise ValueError("--top must be at least 1")

    df = load_latest_annual()
    result, score_columns = build_screener(df)

    output = export_workbook(result, score_columns)

    print("\nNIFTY 100 STOCK SCREENER")
    print("=" * 55)
    print(f"Companies screened: {len(result)}")
    print(f"Latest annual records: {result['screening_year'].min()}–{result['screening_year'].max()}")
    print(f"Presets available: {', '.join(PRESETS)}")
    print(f"Excel report: {output}")

    preset = args.preset or "Balanced"
    score_column = f"{preset.lower().replace(' ', '_')}_score"

    top = result.sort_values(
        score_column, ascending=False, na_position="last"
    ).head(args.top)

    print(f"\nTOP {args.top} — {preset.upper()} SCREEN")
    print(
        top[[
            "company_id", "broad_sector",
            "screening_year", score_column,
        ]].to_string(index=False)
    )


if __name__ == "__main__":
    main()

