
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "output"

KPI_FILE = OUTPUT / "financial_kpis.csv"
SCREENER_FILE = OUTPUT / "nifty100_screener.xlsx"

st.set_page_config(
    page_title="Nifty 100 | Financial Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BG = "#0B1220"
SURFACE = "#111C30"
SURFACE2 = "#17263D"
TEAL = "#14B8A6"
CYAN = "#38BDF8"
PURPLE = "#A78BFA"
AMBER = "#F59E0B"
GREEN = "#34D399"
RED = "#F87171"
TEXT = "#E5EDF8"
MUTED = "#94A3B8"
BORDER = "#26364F"

PALETTE = [
    TEAL, CYAN, PURPLE, AMBER, GREEN,
    "#F472B6", "#818CF8", "#FB923C",
    "#A3E635", "#2DD4BF",
]


# ============================================================
# 2. GLOBAL DESIGN
# ============================================================

st.markdown(
    """
<style>
.stApp {
    background-color: #0B1220;
    color: #E5EDF8;
}

[data-testid="stHeader"] {
    background: rgba(11,18,32,0.96);
}

h1, h2, h3, h4 {
    color: #E5EDF8 !important;
    letter-spacing: -0.4px;
}

h1 {
    font-weight: 800 !important;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #111C30, #17263D);
    border: 1px solid #26364F;
    padding: 18px;
    border-radius: 14px;
    min-height: 112px;
}

[data-testid="stMetricLabel"] {
    color: #94A3B8 !important;
    font-size: 13px !important;
}

[data-testid="stMetricValue"] {
    color: #E5EDF8 !important;
    font-weight: 750;
}

div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div {
    background: #17263D;
    border-color: #26364F;
    border-radius: 9px;
}

div.stButton > button,
div.stDownloadButton > button {
    background: #14B8A6 !important;
    color: #06131C !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 750 !important;
    opacity: 1 !important;
}

div.stDownloadButton > button p,
div.stButton > button p {
    color: #06131C !important;
}

div.stDownloadButton > button:disabled {
    background: #14B8A6 !important;
    color: #06131C !important;
    opacity: 1 !important;
}

div.stButton > button:hover,
div.stDownloadButton > button:hover {
    background: #38BDF8 !important;
    color: #06131C !important;
}

[data-testid="stDataFrame"] {
    border: 1px solid #26364F;
    border-radius: 11px;
}

.hero {
    background: linear-gradient(115deg, #10243A, #123B48);
    border: 1px solid #245466;
    border-radius: 18px;
    padding: 28px 32px;
    margin: 8px 0 20px 0;
}

.hero-label {
    color: #14B8A6;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 2.5px;
    text-transform: uppercase;
}

.hero-title {
    color: #F1F7FF;
    font-size: 36px;
    font-weight: 850;
    margin-top: 9px;
    line-height: 1.25;
}

.hero-subtitle {
    color: #B5C7D9;
    font-size: 14px;
    margin-top: 9px;
}

div[data-testid="stTabs"] button {
    font-weight: 650;
    color: #94A3B8;
}

div[data-testid="stTabs"] button[aria-selected="true"] {
    color: #14B8A6;
    border-bottom-color: #14B8A6;
}

hr {
    border-color: #26364F;
}

</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# 3. LOAD DATA
# ============================================================

@st.cache_data
def load_data():
    if not KPI_FILE.exists():
        raise FileNotFoundError(f"Missing file: {KPI_FILE}")

    raw = pd.read_csv(KPI_FILE)

    required = [
        "company_id",
        "fiscal_year",
        "period_type",
        "record_basis",
    ]

    missing = [c for c in required if c not in raw.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    raw["fiscal_year"] = pd.to_numeric(
        raw["fiscal_year"], errors="coerce"
    )

    annual = raw[
        raw["period_type"].astype(str).str.upper().eq("ANNUAL")
        & raw["record_basis"].astype(str).str.upper().eq("UNAMBIGUOUS")
    ].copy()

    annual = annual.dropna(
        subset=["company_id", "fiscal_year"]
    )

    sort_columns = ["company_id", "fiscal_year"]

    if "period_key" in annual.columns:
        sort_columns.append("period_key")

    annual = annual.sort_values(sort_columns)

    latest = annual.drop_duplicates(
        "company_id", keep="last"
    ).copy()

    for frame in [raw, annual, latest]:
        if "broad_sector" in frame.columns:
            frame["broad_sector"] = (
                frame["broad_sector"]
                .fillna("Unknown")
                .replace("", "Unknown")
            )

    return raw, annual, latest


@st.cache_data
def load_screener():
    if not SCREENER_FILE.exists():
        return None

    return pd.read_excel(SCREENER_FILE)


try:
    raw, annual, latest = load_data()
except Exception as exc:
    st.error(f"Data loading failed: {exc}")
    st.stop()


# ============================================================
# 4. HELPERS
# ============================================================

DISPLAY_NAMES = {
    "company_id": "Company",
    "broad_sector": "Sector",
    "fiscal_year": "Financial Year",
    "screening_year": "Financial Year",
    "sales_cr": "Revenue (₹ Cr)",
    "expenses_cr": "Expenses (₹ Cr)",
    "operating_profit_cr": "Operating Profit (₹ Cr)",
    "net_profit_cr": "Net Profit (₹ Cr)",
    "eps": "EPS (₹)",
    "operating_profit_margin_pct": "Operating Margin (%)",
    "net_profit_margin_pct": "Net Profit Margin (%)",
    "return_on_equity_pct": "ROE (%)",
    "return_on_assets_pct": "ROA (%)",
    "ebitda_cr": "EBITDA (₹ Cr)",
    "ebitda_margin_pct": "EBITDA Margin (%)",
    "debt_to_equity": "Debt / Equity",
    "debt_to_assets": "Debt / Assets",
    "total_assets_cr": "Total Assets (₹ Cr)",
    "total_liabilities_cr": "Total Liabilities (₹ Cr)",
    "total_equity_cr": "Total Equity (₹ Cr)",
    "borrowings_cr": "Borrowings (₹ Cr)",
    "operating_cash_flow_cr": "Operating Cash Flow (₹ Cr)",
    "investing_cash_flow_cr": "Investing Cash Flow (₹ Cr)",
    "financing_cash_flow_cr": "Financing Cash Flow (₹ Cr)",
    "net_cash_flow_cr": "Net Cash Flow (₹ Cr)",
    "free_cash_flow_cr": "Free Cash Flow (₹ Cr)",
    "capex_cr": "CapEx (₹ Cr)",
    "cfo_to_net_profit": "CFO / Net Profit",
    "cfo_to_sales_pct": "CFO / Sales (%)",
    "free_cash_flow_margin_pct": "FCF Margin (%)",
    "capex_to_sales_pct": "CapEx / Sales (%)",
    "revenue_cagr_3y_pct": "Revenue CAGR 3Y (%)",
    "revenue_cagr_5y_pct": "Revenue CAGR 5Y (%)",
    "profit_cagr_3y_pct": "Profit CAGR 3Y (%)",
    "profit_cagr_5y_pct": "Profit CAGR 5Y (%)",
    "market_cap_cr": "Market Cap (₹ Cr)",
    "enterprise_value_cr": "Enterprise Value (₹ Cr)",
    "pe_ratio": "P/E",
    "pb_ratio": "P/B",
    "ev_ebitda": "EV / EBITDA",
    "dividend_yield_pct": "Dividend Yield (%)",
}


def label(column):
    return DISPLAY_NAMES.get(
        column, column.replace("_", " ").title()
    )


def numeric(series):
    return pd.to_numeric(series, errors="coerce")


def fmt(value, suffix="", decimals=2):
    if pd.isna(value):
        return "N/A"
    return f"{value:,.{decimals}f}{suffix}"


def safe_mean(df, column):
    if column not in df.columns:
        return np.nan
    return numeric(df[column]).mean()


def safe_median(df, column):
    if column not in df.columns:
        return np.nan
    return numeric(df[column]).median()


def safe_sum(df, column):
    if column not in df.columns:
        return np.nan
    return numeric(df[column]).sum(min_count=1)


def display_table(df, columns=None, height=420):
    if df is None or df.empty:
        st.info("No records available for this selection.")
        return

    result = df.copy()

    if columns:
        result = result[
            [c for c in columns if c in result.columns]
        ]

    result = result.rename(
        columns={c: label(c) for c in result.columns}
    )

    st.dataframe(
        result,
        use_container_width=True,
        hide_index=True,
        height=height,
    )


def chart_layout(fig, height=420):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial", color=TEXT, size=12),
        title_font=dict(size=17, color=TEXT),
        height=height,
        margin=dict(l=25, r=25, t=65, b=45),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=MUTED),
        ),
        xaxis=dict(gridcolor=BORDER, zerolinecolor=BORDER),
        yaxis=dict(gridcolor=BORDER, zerolinecolor=BORDER),
    )
    return fig


def show_line(df, x, y, title, color=None):
    if x not in df.columns or y not in df.columns:
        st.info("Required data is unavailable.")
        return

    data = df.dropna(subset=[x, y]).copy()

    if data.empty:
        st.info("No valid records available.")
        return

    fig = px.line(
        data.sort_values(x),
        x=x,
        y=y,
        color=color,
        markers=True,
        title=title,
        color_discrete_sequence=PALETTE,
        labels={x: label(x), y: label(y)},
    )

    chart_layout(fig)
    st.plotly_chart(fig, use_container_width=True)


def show_bar(
    df,
    x,
    y,
    title="Financial Analysis",
    horizontal=False,
):
    if x not in df.columns or y not in df.columns:
        st.info("Required data is unavailable.")
        return

    data = df.dropna(subset=[x, y]).copy()

    if data.empty:
        st.info("No valid records available.")
        return

    if horizontal:
        data = data.sort_values(y, ascending=True)

        fig = px.bar(
            data,
            x=y,
            y=x,
            orientation="h",
            title=title,
            color_discrete_sequence=[TEAL],
            labels={x: label(x), y: label(y)},
        )
    else:
        fig = px.bar(
            data,
            x=x,
            y=y,
            title=title,
            color_discrete_sequence=[TEAL],
            labels={x: label(x), y: label(y)},
        )

    chart_layout(fig)
    st.plotly_chart(fig, use_container_width=True)


def metric_row(items):
    cols = st.columns(len(items))

    for col, (title, value) in zip(cols, items):
        with col:
            st.metric(title, value)


def download_csv(df, filename):
    st.download_button(
        label="⬇ Download CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=filename,
        mime="text/csv",
        key=f"download_{filename}",
    )


def safe_nlargest(df, column, n=15):
    if column not in df.columns:
        return df.head(0)
    data = df.copy()
    data[column] = numeric(data[column])
    return data.dropna(subset=[column]).nlargest(n, column)


def safe_nsmallest(df, column, n=15):
    if column not in df.columns:
        return df.head(0)
    data = df.copy()
    data[column] = numeric(data[column])
    return data.dropna(subset=[column]).nsmallest(n, column)


# ============================================================
# 5. HERO HEADER
# ============================================================

st.markdown(
    """
<div class="hero">
    <div class="hero-label">NIFTY 100 • RESEARCH TERMINAL</div>
    <div class="hero-title">Financial Intelligence Platform</div>
    <div class="hero-subtitle">
        Company fundamentals • Financial health • Growth analysis
        • Peer screening • Cash flow • Valuation
    </div>
</div>
""",
    unsafe_allow_html=True,
)


# ============================================================
# 6. GLOBAL FILTERS
# ============================================================

all_sectors = sorted(
    latest["broad_sector"].fillna("Unknown").unique().tolist()
)

f1, f2, f3 = st.columns([2, 2, 2])

with f1:
    selected_sectors = st.multiselect(
        "Select sectors",
        options=all_sectors,
        default=all_sectors,
    )

sector_filtered = latest[
    latest["broad_sector"].isin(selected_sectors)
].copy()

available_companies = sorted(
    sector_filtered["company_id"].dropna().unique().tolist()
)

if not available_companies:
    st.warning("No companies match the selected sectors.")
    st.stop()

with f2:
    selected_company = st.selectbox(
        "Select company",
        available_companies,
    )

years = sorted(
    annual["fiscal_year"].dropna().astype(int).unique().tolist()
)

with f3:
    if years:
        year_range = st.select_slider(
            "Financial year range",
            options=years,
            value=(years[0], years[-1]),
        )
    else:
        year_range = (0, 0)

company_history = annual[
    annual["company_id"].eq(selected_company)
    & annual["fiscal_year"].between(*year_range)
].sort_values("fiscal_year").copy()

company_latest = latest[
    latest["company_id"].eq(selected_company)
].copy()

company_row = (
    company_latest.iloc[0]
    if not company_latest.empty
    else pd.Series(dtype=object)
)

st.info(
    f"Dataset coverage: {len(latest)} companies  |  "
    f"Annual records: {len(annual)}  |  "
    f"Fiscal years: {min(years) if years else 'N/A'}–"
    f"{max(years) if years else 'N/A'}"
)


# ============================================================
# 7. NAVIGATION
# ============================================================

tabs = st.tabs([
    "Overview",
    "Stock Screener",
    "Company Profile",
    "Financial Trends",
    "Profitability",
    "Balance Sheet",
    "Cash Flow",
    "Valuation",
])


# ============================================================
# 8. OVERVIEW
# ============================================================

with tabs[0]:
    st.subheader("Market Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Companies", str(len(sector_filtered)))

    c2.metric(
        "Aggregate Revenue",
        fmt(safe_sum(sector_filtered, "sales_cr"), " Cr", 0),
    )

    c3.metric(
        "Median ROE",
        fmt(safe_median(sector_filtered, "return_on_equity_pct"), "%"),
    )

    c4.metric(
        "Median Operating Margin",
        fmt(
            safe_median(
                sector_filtered,
                "operating_profit_margin_pct",
            ),
            "%",
        ),
    )

    st.divider()

    left, right = st.columns(2)

    with left:
        st.markdown("#### Revenue by Sector")

        sector_revenue = (
            sector_filtered.groupby("broad_sector", as_index=False)
            ["sales_cr"].sum()
            .sort_values("sales_cr", ascending=False)
        )

        show_bar(
            sector_revenue,
            "broad_sector",
            "sales_cr",
            "Revenue by Sector",
        )

    with right:
        st.markdown("#### Median ROE by Sector")

        sector_roe = (
            sector_filtered.groupby("broad_sector", as_index=False)
            ["return_on_equity_pct"].median()
            .sort_values("return_on_equity_pct", ascending=False)
        )

        show_bar(
            sector_roe,
            "broad_sector",
            "return_on_equity_pct",
            "Median ROE by Sector",
        )

        st.caption(
            "Median is used to reduce the influence of extreme values."
        )

    st.divider()
    st.markdown("#### Company Snapshot")

    snapshot = sector_filtered.sort_values(
        "sales_cr", ascending=False
    )

    display_table(
        snapshot,
        [
            "company_id",
            "broad_sector",
            "fiscal_year",
            "sales_cr",
            "net_profit_cr",
            "operating_profit_margin_pct",
            "return_on_equity_pct",
        ],
    )

    download_csv(snapshot, "nifty100_company_snapshot.csv")


# ============================================================
# 9. STOCK SCREENER
# ============================================================

with tabs[1]:
    st.subheader("Stock Screener")
    st.caption(
        "Compare companies using financial screening scores."
    )

    screen = load_screener()

    if screen is None:
        st.warning(
            "Screener workbook not found. Run the screener engine first."
        )
    else:
        score_options = {
            "Quality": "quality_score",
            "Growth": "growth_score",
            "Profitability": "profitability_score",
            "Cash Flow": "cash_flow_score",
            "Low Debt": "low_debt_score",
            "Balanced": "balanced_score",
        }

        valid_presets = {
            name: column
            for name, column in score_options.items()
            if column in screen.columns
        }

        if not valid_presets:
            st.error("No screener score columns found.")
        else:
            a, b, c = st.columns([2, 1, 1])

            with a:
                preset = st.selectbox(
                    "Screening strategy",
                    list(valid_presets.keys()),
                )

            with b:
                minimum_score = st.slider(
                    "Minimum score", 0, 100, 0
                )

            with c:
                top_n = st.selectbox(
                    "Show companies",
                    [10, 20, 30, 50, 100],
                )

            score_column = valid_presets[preset]

            if "broad_sector" in screen.columns:
                screen["broad_sector"] = (
                    screen["broad_sector"]
                    .fillna("Unknown")
                    .replace("", "Unknown")
                )
                screen = screen[
                    screen["broad_sector"].isin(selected_sectors)
                ].copy()

            screen[score_column] = numeric(screen[score_column])

            screen = screen[
                screen[score_column].ge(minimum_score)
            ].copy()

            screen = screen.sort_values(
                score_column, ascending=False
            ).head(top_n)

            st.divider()

            metric_row([
                ("Strategy", preset),
                ("Companies shown", str(len(screen))),
                (
                    "Top score",
                    fmt(screen[score_column].max()),
                ),
            ])

            display_table(
                screen,
                [
                    "company_id",
                    "broad_sector",
                    "screening_year",
                    "sales_cr",
                    "net_profit_cr",
                    "return_on_equity_pct",
                    "revenue_cagr_3y_pct",
                    "profit_cagr_3y_pct",
                    score_column,
                    "overall_rank",
                ],
            )

            show_bar(
                screen,
                "company_id",
                score_column,
                f"Top {len(screen)} — {preset}",
                horizontal=True,
            )

            download_csv(
                screen,
                f"nifty100_{preset.lower().replace(' ', '_')}_screen.csv",
            )

            st.info(
                "Scores are screening indicators, not investment "
                "recommendations. A high score does not guarantee returns."
            )


# ============================================================
# 10. COMPANY PROFILE
# ============================================================

with tabs[2]:
    st.subheader(f"Company Profile — {selected_company}")

    if company_row.empty:
        st.warning("Company record unavailable.")
    else:
        st.caption(
            f"Sector: {company_row.get('broad_sector', 'Unknown')} "
            f"• Latest fiscal year: {int(company_row['fiscal_year'])}"
        )

        metric_row([
            (
                "Revenue",
                fmt(company_row.get("sales_cr"), " Cr", 0),
            ),
            (
                "Net Profit",
                fmt(company_row.get("net_profit_cr"), " Cr", 0),
            ),
            (
                "ROE",
                fmt(company_row.get("return_on_equity_pct"), "%"),
            ),
            (
                "Debt / Equity",
                fmt(company_row.get("debt_to_equity"), "x"),
            ),
        ])

        st.divider()
        st.markdown("#### Financial History")

        display_table(
            company_history,
            [
                "fiscal_year",
                "sales_cr",
                "operating_profit_cr",
                "net_profit_cr",
                "eps",
                "operating_profit_margin_pct",
                "return_on_equity_pct",
                "return_on_assets_pct",
                "debt_to_equity",
            ],
        )

        st.markdown("#### Historical Revenue and Profit")

        left, right = st.columns(2)

        with left:
            show_line(
                company_history,
                "fiscal_year",
                "sales_cr",
                f"{selected_company} — Revenue",
            )

        with right:
            show_line(
                company_history,
                "fiscal_year",
                "net_profit_cr",
                f"{selected_company} — Net Profit",
            )

        st.markdown("#### Growth Metrics")

        display_table(
            company_latest,
            [
                "revenue_cagr_3y_pct",
                "revenue_cagr_5y_pct",
                "profit_cagr_3y_pct",
                "profit_cagr_5y_pct",
                "eps_cagr_3y_pct",
                "eps_cagr_5y_pct",
            ],
        )

        download_csv(
            company_history,
            f"{selected_company}_financial_history.csv",
        )


# ============================================================
# 11. FINANCIAL TRENDS
# ============================================================

with tabs[3]:
    st.subheader("Financial Trends")
    st.caption("Examine the historical performance of a company.")

    trend_company = st.selectbox(
        "Company for trend analysis",
        available_companies,
        index=available_companies.index(selected_company),
        key="trend_company",
    )

    company_trend = annual[
        annual["company_id"].eq(trend_company)
        & annual["fiscal_year"].between(*year_range)
    ].sort_values("fiscal_year")

    trend_metrics = {
        "Revenue": "sales_cr",
        "Operating Profit": "operating_profit_cr",
        "Net Profit": "net_profit_cr",
        "EPS": "eps",
        "EBITDA": "ebitda_cr",
        "Operating Cash Flow": "operating_cash_flow_cr",
    }

    metric_name = st.selectbox(
        "Select financial metric",
        list(trend_metrics.keys()),
    )

    show_line(
        company_trend,
        "fiscal_year",
        trend_metrics[metric_name],
        f"{trend_company} — {metric_name} Trend",
    )

    left, right = st.columns(2)

    with left:
        show_line(
            company_trend,
            "fiscal_year",
            "operating_profit_margin_pct",
            "Operating Margin History",
        )

    with right:
        show_line(
            company_trend,
            "fiscal_year",
            "return_on_equity_pct",
            "ROE History",
        )

    display_table(
        company_trend,
        [
            "fiscal_year",
            "sales_cr",
            "operating_profit_cr",
            "net_profit_cr",
            "eps",
            "ebitda_cr",
        ],
    )


# ============================================================
# 12. PROFITABILITY
# ============================================================

with tabs[4]:
    st.subheader("Profitability Analysis")
    st.caption(
        "Extreme observations are retained and flagged for review."
    )

    profitability = sector_filtered.copy()

    roe_column = "return_on_equity_pct"
    opm_column = "operating_profit_margin_pct"

    if roe_column in profitability.columns:
        profitability["roe_status"] = numeric(
            profitability[roe_column]
        ).apply(
            lambda value: (
                "Missing" if pd.isna(value)
                else "Review — extreme value"
                if value < -100 or value > 100
                else "Within display range"
            )
        )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Median ROE",
        fmt(safe_median(profitability, roe_column), "%"),
    )

    c2.metric(
        "Median Operating Margin",
        fmt(safe_median(profitability, opm_column), "%"),
    )

    c3.metric(
        "ROE values flagged",
        str(
            profitability["roe_status"]
            .eq("Review — extreme value").sum()
        ) if "roe_status" in profitability.columns else "N/A",
    )

    st.divider()

    left, right = st.columns(2)

    with left:
        roe_data = profitability.dropna(
            subset=[roe_column]
        ).copy()

        if not roe_data.empty:
            fig = px.box(
                roe_data,
                x="broad_sector",
                y=roe_column,
                color="broad_sector",
                points="outliers",
                title="ROE Distribution by Sector",
                color_discrete_sequence=PALETTE,
            )
            chart_layout(fig, 450)
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    with right:
        opm_data = safe_nlargest(
            profitability, opm_column, 15
        )

        show_bar(
            opm_data,
            "company_id",
            opm_column,
            "Top 15 Operating Margins",
            horizontal=True,
        )

    st.markdown("#### ROE Outlier Review")

    flagged = (
        profitability[
            profitability["roe_status"].eq(
                "Review — extreme value"
            )
        ].copy()
        if "roe_status" in profitability.columns
        else pd.DataFrame()
    )

    if flagged.empty:
        st.success("No ROE values outside the review range.")
    else:
        display_table(
            flagged,
            [
                "company_id",
                "broad_sector",
                "return_on_equity_pct",
                "return_on_assets_pct",
                "net_profit_cr",
                "total_equity_cr",
                "roe_status",
            ],
        )

    st.markdown("#### Profitability Metrics")

    display_table(
        profitability,
        [
            "company_id",
            "broad_sector",
            "operating_profit_margin_pct",
            "net_profit_margin_pct",
            "return_on_equity_pct",
            "return_on_assets_pct",
            "ebitda_margin_pct",
            "effective_tax_rate_pct",
        ],
    )


# ============================================================
# 13. BALANCE SHEET
# ============================================================

with tabs[5]:
    st.subheader("Balance Sheet Analysis")

    balance = sector_filtered.copy()

    metric_row([
        (
            "Median Debt / Equity",
            fmt(safe_median(balance, "debt_to_equity"), "x"),
        ),
        (
            "Median Debt / Assets",
            fmt(safe_median(balance, "debt_to_assets"), "x"),
        ),
        (
            "Total Assets",
            fmt(safe_sum(balance, "total_assets_cr"), " Cr", 0),
        ),
    ])

    left, right = st.columns(2)

    with left:
        top_assets = safe_nlargest(
            balance, "total_assets_cr", 15
        )

        show_bar(
            top_assets,
            "company_id",
            "total_assets_cr",
            "Largest Companies by Assets",
            horizontal=True,
        )

    with right:
        debt_data = safe_nsmallest(
            balance, "debt_to_equity", 15
        )

        show_bar(
            debt_data,
            "company_id",
            "debt_to_equity",
            "Lowest Debt-to-Equity",
            horizontal=True,
        )

    st.markdown("#### Balance Sheet Metrics")

    display_table(
        balance,
        [
            "company_id",
            "broad_sector",
            "total_assets_cr",
            "total_liabilities_cr",
            "total_equity_cr",
            "borrowings_cr",
            "debt_to_equity",
            "debt_to_assets",
            "equity_to_assets",
            "asset_turnover",
            "fixed_asset_turnover",
        ],
    )

    st.caption(
        "Debt ratios can differ structurally across financial and "
        "non-financial sectors. Compare companies within relevant peers."
    )


# ============================================================
# 14. CASH FLOW
# ============================================================

with tabs[6]:
    st.subheader("Cash Flow Intelligence")
    st.caption(
        f"Historical cash flow analysis for {selected_company}."
    )

    cash_history = company_history.copy()

    cash_metrics = [
        "operating_cash_flow_cr",
        "investing_cash_flow_cr",
        "financing_cash_flow_cr",
        "net_cash_flow_cr",
        "free_cash_flow_cr",
    ]

    available_cash_metrics = [
        column for column in cash_metrics
        if column in cash_history.columns
    ]

    if available_cash_metrics:
        cash_long = cash_history[
            ["fiscal_year"] + available_cash_metrics
        ].melt(
            id_vars="fiscal_year",
            var_name="Cash Flow Type",
            value_name="Amount (₹ Cr)",
        )

        cash_names = {
            "operating_cash_flow_cr": "Operating",
            "investing_cash_flow_cr": "Investing",
            "financing_cash_flow_cr": "Financing",
            "net_cash_flow_cr": "Net Cash Flow",
            "free_cash_flow_cr": "Free Cash Flow",
        }

        cash_long["Cash Flow Type"] = cash_long[
            "Cash Flow Type"
        ].map(cash_names)

        cash_long["Amount (₹ Cr)"] = numeric(
            cash_long["Amount (₹ Cr)"]
        )

        fig = px.bar(
            cash_long,
            x="fiscal_year",
            y="Amount (₹ Cr)",
            color="Cash Flow Type",
            barmode="group",
            title=f"{selected_company} — Cash Flow Components",
            color_discrete_sequence=PALETTE,
        )

        chart_layout(fig, 430)
        st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)

    with left:
        show_line(
            cash_history,
            "fiscal_year",
            "operating_cash_flow_cr",
            "Operating Cash Flow History",
        )

    with right:
        show_line(
            cash_history,
            "fiscal_year",
            "free_cash_flow_cr",
            "Source-Reported Free Cash Flow History",
        )

    st.markdown("#### Cash Flow Ratios")

    display_table(
        cash_history,
        [
            "fiscal_year",
            "operating_cash_flow_cr",
            "investing_cash_flow_cr",
            "financing_cash_flow_cr",
            "net_cash_flow_cr",
            "free_cash_flow_cr",
            "capex_cr",
            "cfo_to_net_profit",
            "cfo_to_sales_pct",
            "free_cash_flow_margin_pct",
        ],
    )

    st.warning(
        "FCF and CapEx are source-reported metrics. Their definitions "
        "and source limitations should be considered during interpretation."
    )


# ============================================================
# 15. VALUATION
# ============================================================

with tabs[7]:
    st.subheader("Valuation Analysis")

    valuation_columns = [
        "market_cap_cr",
        "enterprise_value_cr",
        "pe_ratio",
        "pb_ratio",
        "ev_ebitda",
        "dividend_yield_pct",
    ]

    available_valuation_columns = [
        column for column in valuation_columns
        if column in raw.columns
    ]

    if not available_valuation_columns:
        st.warning("Valuation columns are unavailable.")
    else:
        valuation = raw.dropna(
            subset=available_valuation_columns,
            how="all",
        ).copy()

        if valuation.empty:
            st.warning("No valuation records available.")
        else:
            valuation["fiscal_year"] = numeric(
                valuation["fiscal_year"]
            )

            valuation_years = sorted(
                valuation["fiscal_year"]
                .dropna()
                .astype(int)
                .unique()
            )

            if not valuation_years:
                st.warning("No valid valuation years available.")
            else:
                chosen_year = st.selectbox(
                    "Select valuation year",
                    valuation_years,
                    index=len(valuation_years) - 1,
                    key="valuation_year",
                )

                year_data = valuation[
                    valuation["fiscal_year"].eq(chosen_year)
                ].copy()

                c1, c2, c3, c4 = st.columns(4)

                c1.metric(
                    "Companies",
                    str(year_data["company_id"].nunique()),
                )

                c2.metric(
                    "Median P/E",
                    fmt(safe_median(year_data, "pe_ratio"), "x"),
                )

                c3.metric(
                    "Median P/B",
                    fmt(safe_median(year_data, "pb_ratio"), "x"),
                )

                c4.metric(
                    "Median EV / EBITDA",
                    fmt(safe_median(year_data, "ev_ebitda"), "x"),
                )

                st.divider()

                left, right = st.columns(2)

                with left:
                    pe_data = year_data.dropna(
                        subset=["pe_ratio"]
                    )

                    if "market_cap_cr" in pe_data.columns:
                        pe_data = pe_data.nlargest(
                            15, "market_cap_cr"
                        )

                    show_bar(
                        pe_data,
                        "company_id",
                        "pe_ratio",
                        "P/E Multiples — Largest Companies",
                        horizontal=True,
                    )

                with right:
                    pb_data = year_data.dropna(
                        subset=["pb_ratio"]
                    )

                    if "market_cap_cr" in pb_data.columns:
                        pb_data = pb_data.nlargest(
                            15, "market_cap_cr"
                        )

                    show_bar(
                        pb_data,
                        "company_id",
                        "pb_ratio",
                        "P/B Multiples — Largest Companies",
                        horizontal=True,
                    )

                st.markdown("#### Valuation Multiples")

                display_table(
                    year_data.sort_values(
                        "market_cap_cr",
                        ascending=False,
                    ) if "market_cap_cr" in year_data.columns
                    else year_data,
                    [
                        "company_id",
                        "fiscal_year",
                        "market_cap_cr",
                        "enterprise_value_cr",
                        "pe_ratio",
                        "pb_ratio",
                        "ev_ebitda",
                        "dividend_yield_pct",
                    ],
                )

                download_csv(
                    year_data,
                    f"nifty100_valuation_{chosen_year}.csv",
                )

                st.info(
                    "Valuation records are displayed separately from "
                    "annual financial statement records. No unverified "
                    "date matching is assumed."
                )


# ============================================================
# 16. FOOTER — SINGLE HTML BLOCK
# ============================================================

st.divider()

st.markdown(
    """
<div style="text-align:center; padding:18px 0 25px 0;">
    <div style="
        color:#14B8A6;
        font-weight:800;
        letter-spacing:1.5px;
        font-size:15px;
    ">
        NIFTY 100 FINANCIAL INTELLIGENCE
    </div>
    <div style="
        color:#94A3B8;
        font-size:12px;
        margin-top:7px;
    ">
        Financial analysis and research platform
    </div>
    <div style="
        color:#64748B;
        font-size:11px;
        margin-top:6px;
    ">
        Analytical insights only • Not investment advice
    </div>
</div>
""",
    unsafe_allow_html=True,
)
