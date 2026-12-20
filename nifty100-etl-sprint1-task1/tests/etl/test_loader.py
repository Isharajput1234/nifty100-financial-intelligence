import sqlite3
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from etl.loader import normalize_columns

def test_normalize_columns_handles_spaces_and_duplicates():
    assert normalize_columns(["Company Name", "ROE %", "Company Name"]) == ["company_name", "roe_pct", "company_name_2"]

def test_database_has_expected_source_tables():
    db = Path(__file__).resolve().parents[2] / "db" / "nifty100.db"
    with sqlite3.connect(db) as con:
        names = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        expected = {"analysis", "balancesheet", "cashflow", "companies", "documents", "financial_ratios", "market_cap", "peer_groups", "profitandloss", "prosandcons", "sectors", "stock_prices", "etl_load_audit"}
        assert expected <= names
        assert con.execute("SELECT COUNT(*) FROM companies").fetchone()[0] == 92
        assert con.execute("SELECT COUNT(*) FROM cashflow").fetchone()[0] == 1187
        assert con.execute("SELECT COUNT(*) FROM etl_load_audit WHERE status='LOADED'").fetchone()[0] == 12
