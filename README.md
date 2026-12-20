<<<<<<< HEAD
# Nifty 100 Financial Intelligence Platform

A data analytics platform for exploring financial performance, profitability, balance-sheet strength, cash flows, valuation metrics, and stock-screening insights for companies in the Nifty 100 universe.

The project combines an ETL pipeline, data-quality validation, financial KPI calculations, a stock screener, and an interactive Streamlit dashboard.

---

## 1. Project Overview

The objective of this project is to transform raw financial datasets into structured, validated, and decision-support-oriented financial insights.

The platform focuses on:

- Financial statement analysis
- Profitability and operational efficiency
- Balance-sheet strength and leverage
- Cash-flow analysis
- Historical financial growth
- Valuation metrics
- Company screening and comparison
- Data-quality validation and exception tracking

**Important:** This platform is intended for financial analysis and educational research. It does not provide investment advice or guaranteed stock recommendations.

## 2. Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Processing | Pandas, NumPy |
| Database | SQLite, SQLAlchemy |
| Visualization | Plotly |
| Dashboard | Streamlit |
| Excel Export | OpenPyXL |
| Testing | Pytest, Pytest-Cov |
| Code Quality | Black, Ruff |

## 3. Project Architecture

The platform is organized into the following major components:

```text
nifty100-financial-intelligence/
│
├── data/
│   └── raw/                         # Source Excel datasets
│
├── nifty100-etl-sprint1-task1/
│   ├── db/
│   │   └── nifty100.db              # SQLite database
│   ├── output/
│   │   └── load_audit.csv           # ETL audit output
│   ├── src/
│   │   └── etl/
│   │       └── loader.py            # ETL loader
│   └── tests/
│       └── etl/
│           └── test_loader.py
│
├── src/
│   ├── analytics/
│   │   ├── ratio_engine.py          # Financial KPI calculations
│   │   └── screener.py              # Stock screening logic
│   │
│   ├── dashboard/
│   │   └── app.py                   # Streamlit dashboard
│   │
│   └── etl/
│       └── validator.py             # Data-quality validation
│
├── tests/
│   └── etl/
│       └── test_validator.py
│
├── output/
│   ├── financial_kpis.csv
│   ├── nifty100_screener.xlsx
│   ├── validation_failures.csv
│   ├── validation_summary.csv
│   └── ratio_engine_exceptions.csv
│
├── README.md
├── requirements.txt
└── .gitignore
```

## 4. ETL Pipeline

The ETL component processes the source Excel workbooks and loads them into a SQLite database.

### Key operations

1. Reads configured Excel source files.
2. Uses verified header rows.
3. Normalizes column names into lowercase snake_case.
4. Loads source data into individual database tables.
5. Adds source lineage columns:
   - `_source_file`
   - `_source_row_number`
6. Maintains an ETL audit trail.

The pipeline preserves source records, including duplicates. It does not automatically correct financial values or remove conflicting records.

### Database

The SQLite database contains 13 tables:

- analysis
- balancesheet
- cashflow
- companies
- documents
- financial_ratios
- market_cap
- peer_groups
- profitandloss
- prosandcons
- sectors
- stock_prices
- etl_load_audit

Database location:

`nifty100-etl-sprint1-task1/db/nifty100.db`

## 5. Data Quality and Validation

The validation component checks data consistency and identifies exceptions before financial analysis.

Key validation areas include:

- Company ID mapping
- Missing and invalid values
- Duplicate records
- Conflicting financial records
- Financial statement consistency
- Cash-flow reconciliation
- Stock-price OHLC anomalies
- Reporting-period classification

### Validation outputs

| File | Purpose |
|---|---|
| `validation_failures.csv` | Detailed validation exceptions |
| `validation_summary.csv` | Summary of validation results |
| `company_mapping_audit.csv` | Company mapping review |
| `duplicate_classification_audit.csv` | Duplicate classification |
| `ratio_engine_exceptions.csv` | KPI calculation exceptions |

Source inconsistencies are retained as exceptions instead of being silently corrected.

## 6. Financial Analytics Engine

The analytics engine calculates financial performance indicators from the available financial datasets.

### Main analytical areas

**Profitability**
- Operating Profit Margin
- Net Profit Margin
- Return on Assets
- EBITDA Margin

**Leverage and coverage**
- Debt-to-Equity Ratio
- Interest Coverage Ratio

**Cash-flow analysis**
- Cash Flow from Operations
- Cash Flow from Investing
- Free Cash Flow calculation
- Cash-flow ratios

**Growth analysis**
- Revenue growth
- Profit growth
- Three-year CAGR
- Five-year CAGR

**Valuation**
- Market Capitalization
- Enterprise Value
- Price-to-Earnings Ratio
- Price-to-Book Ratio
- EV/EBITDA
- Dividend Yield

Valuation data is maintained separately where a reliable date-level match with financial statement records has not been established.

## 7. Stock Screener

The stock screener allows companies to be evaluated using different financial criteria.

The implemented screening presets include:

1. Quality
2. Growth
3. Profitability
4. Cash Flow
5. Low Debt
6. Balanced

The screener generates company-level screening results and supports Excel export.

Output:

`output/nifty100_screener.xlsx`

Screening scores are analytical indicators based on available data and should not be interpreted as guaranteed investment outcomes.

## 8. Interactive Dashboard

The Streamlit dashboard provides an interactive interface for exploring financial metrics and company performance.

### Dashboard sections

- Overview
- Stock Screener
- Company Profile
- Financial Trends
- Profitability
- Balance Sheet
- Cash Flow
- Valuation

Users can explore available financial information through company, sector, and year filters.

### Run the dashboard

Activate the virtual environment and run the following command from the project root:

```powershell
python -m streamlit run .\src\dashboard\app.py
```

## 9. Installation and Setup

### Prerequisites

- Python 3.13
- Windows PowerShell or a compatible terminal
- Git (optional)

### Step 1: Clone the repository

```bash
git clone <repository-url>
cd nifty100-financial-intelligence
```

### Step 2: Create a virtual environment

```powershell
python -m venv .venv
```

### Step 3: Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 4: Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### Step 5: Run the dashboard

```powershell
python -m streamlit run .\src\dashboard\app.py
```

The repository should contain the required source datasets and database before running components that depend on them.

## 10. Testing

The project uses Pytest for automated testing.

Run all discovered tests:

```powershell
python -m pytest -q
```

Run tests with coverage:

```powershell
python -m pytest --cov=src --cov-report=term-missing -q
```

The current test suite includes basic ETL loader and data-validator checks.

Additional automated coverage for the financial analytics engine, stock screener, and dashboard remains a potential improvement.

## 11. Known Data Limitations

Financial datasets can contain missing records, inconsistent company identifiers, duplicate entries, conflicting financial values, and unusual reporting periods.

The project therefore maintains an exception-based validation approach.

Important limitations:

- Some source company identifiers require manual verification.
- Conflicting source records are not automatically reconciled.
- Certain financial records have unusual reporting periods.
- Market-cap and valuation records do not necessarily have a verified one-to-one match with all financial statement periods.
- Some source-reported financial ratios may differ from independently calculated ratios.
- Financial outputs depend on the completeness and reliability of the underlying source data.

These limitations should be considered when interpreting the dashboard and screening results.

## 12. Future Enhancements

Potential future improvements include:

- Expanded automated tests for analytics and screening
- More comprehensive dashboard testing
- Additional peer-group benchmarking
- Automated data refresh and scheduled ETL execution
- Improved financial anomaly detection
- Reproducible dependency versions
- Exportable analytical reports
- API-based access to financial metrics

## 13. Disclaimer

This project is developed for educational, analytical, and research purposes.

The financial metrics and screening results are derived from available source datasets and may contain limitations or inaccuracies. They should not be treated as personalized financial advice or as a substitute for independent investment research.
=======
# nifty100-financial-intelligence
End-to-end financial analytics platform using Python, SQL, Streamlit, FastAPI and Machine Learning.
>>>>>>> f623d1babdca979188e126e1199529e610b20574
