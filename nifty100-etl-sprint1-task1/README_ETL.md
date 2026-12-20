# Nifty 100 ETL - Sprint 1, Task ETL-01

## What this does
- Reads the 12 configured Excel source files from `data/raw/`.
- Uses the verified header row for each workbook.
- Normalizes column names to lowercase snake_case.
- Loads one SQLite table per workbook into `db/nifty100.db`.
- Adds `_source_file` and `_source_row_number` lineage columns.
- Preserves duplicate source records; no deduplication or financial-value correction is performed.
- Writes `output/load_audit.csv` and a database table named `etl_load_audit`.

## Run from project root (Windows PowerShell)
```powershell
pip install -r requirements-etl.txt
python src/etl/loader.py --raw-dir data/raw --db db/nifty100.db --output-dir output
```

If running the root copy instead, use `python etl.py` with the same arguments.

## Expected source row counts
| Table | Rows |
|---|---:|
| analysis | 20 |
| balancesheet | 1,312 |
| cashflow | 1,187 |
| companies | 92 |
| documents | 1,585 |
| financial_ratios | 1,184 |
| market_cap | 552 |
| peer_groups | 56 |
| profitandloss | 1,276 |
| prosandcons | 16 |
| sectors | 92 |
| stock_prices | 5,520 |

## Validation
Run `pytest tests/etl -q` after installing pytest. This task checks basic schema creation and key row counts. It does not claim all Sprint 1 data-quality rules are implemented.
