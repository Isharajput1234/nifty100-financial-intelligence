"""Load the 12 Nifty 100 Excel source files into SQLite without deduplicating rows."""
from __future__ import annotations
import argparse, re, sqlite3
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

HEADER_CONFIG = {
    "analysis.xlsx": 1, "balancesheet.xlsx": 1, "cashflow.xlsx": 1,
    "companies.xlsx": 1, "documents.xlsx": 1, "profitandloss.xlsx": 1,
    "prosandcons.xlsx": 1, "financial_ratios.xlsx": 0, "market_cap.xlsx": 0,
    "peer_groups.xlsx": 0, "sectors.xlsx": 0, "stock_prices.xlsx": 0,
}

def snake_case(value: object) -> str:
    s = str(value).strip().replace("%", " pct ").replace("&", " and ")
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()
    return s or "unnamed_column"

def normalize_columns(columns) -> list[str]:
    result, seen = [], {}
    for col in columns:
        base = snake_case(col)
        seen[base] = seen.get(base, 0) + 1
        result.append(base if seen[base] == 1 else f"{base}_{seen[base]}")
    return result

def load_sources(raw_dir: Path, db_path: Path, output_dir: Path) -> pd.DataFrame:
    raw_dir, output_dir = Path(raw_dir), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    audit_rows = []
    conn = sqlite3.connect(db_path)
    try:
        for filename, header in HEADER_CONFIG.items():
            source = raw_dir / filename
            table = filename.removesuffix(".xlsx").lower()
            started = datetime.now(timezone.utc).isoformat(timespec="seconds")
            if not source.exists():
                audit_rows.append(dict(source_file=filename, table_name=table, header_row=header+1,
                    row_count=0, column_count=0, status="MISSING_FILE", loaded_at_utc=started, error="File not found"))
                continue
            try:
                df = pd.read_excel(source, header=header, engine="openpyxl")
                df = df.dropna(axis=1, how="all")
                df.columns = normalize_columns(df.columns)
                # Preserve source values and duplicate rows; add lineage fields.
                df["_source_file"] = filename
                df["_source_row_number"] = range(header + 2, header + 2 + len(df))
                df.to_sql(table, conn, if_exists="replace", index=False)
                audit_rows.append(dict(source_file=filename, table_name=table, header_row=header+1,
                    row_count=len(df), column_count=len(df.columns)-2, status="LOADED",
                    loaded_at_utc=started, error=""))
            except Exception as exc:
                audit_rows.append(dict(source_file=filename, table_name=table, header_row=header+1,
                    row_count=0, column_count=0, status="FAILED", loaded_at_utc=started, error=str(exc)))
        audit = pd.DataFrame(audit_rows)
        audit.to_sql("etl_load_audit", conn, if_exists="replace", index=False)
        conn.commit()
    finally:
        conn.close()
    audit.to_csv(output_dir / "load_audit.csv", index=False)
    return audit

def main():
    parser = argparse.ArgumentParser(description="Ingest Nifty 100 Excel sources into SQLite")
    parser.add_argument("--raw-dir", default="data/raw")
    parser.add_argument("--db", default="db/nifty100.db")
    parser.add_argument("--output-dir", default="output")
    args = parser.parse_args()
    audit = load_sources(Path(args.raw_dir), Path(args.db), Path(args.output_dir))
    print(audit[["source_file", "row_count", "status"]].to_string(index=False))
    print(f"\nLoaded {int((audit.status == 'LOADED').sum())}/{len(audit)} source files")
    if (audit.status != "LOADED").any():
        raise SystemExit(1)

if __name__ == "__main__":
    main()
