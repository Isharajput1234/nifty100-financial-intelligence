
import sqlite3

from src.etl.validator import RULES, run_validation


def test_validator_has_16_rules():
    assert len(RULES) == 16


def test_validator_writes_reports(tmp_path):

    db = tmp_path / "test.db"

    conn = sqlite3.connect(db)

    conn.executescript("""
        CREATE TABLE companies(id TEXT);
        INSERT INTO companies VALUES ('ABC');

        CREATE TABLE balancesheet(
            company_id TEXT, year TEXT,
            total_assets REAL, total_liabilities REAL
        );
        INSERT INTO balancesheet
        VALUES ('ABC', '2024', 100, 100);

        CREATE TABLE cashflow(
            company_id TEXT, year TEXT,
            operating_activity REAL,
            investing_activity REAL,
            financing_activity REAL,
            net_cash_flow REAL
        );
        INSERT INTO cashflow
        VALUES ('ABC', '2024', 10, -2, 1, 9);

        CREATE TABLE profitandloss(
            company_id TEXT, year TEXT,
            sales REAL, net_profit REAL
        );
        INSERT INTO profitandloss
        VALUES ('ABC', '2024', 100, 10);

        CREATE TABLE financial_ratios(
            company_id TEXT, year TEXT
        );

        CREATE TABLE market_cap(
            company_id TEXT, year TEXT,
            market_cap_crore REAL
        );
        INSERT INTO market_cap
        VALUES ('ABC', 2024, 100);

        CREATE TABLE documents(
            company_id TEXT, year INTEGER
        );
        INSERT INTO documents VALUES ('ABC', 2024);

        CREATE TABLE stock_prices(
            company_id TEXT, date TEXT,
            open_price REAL, high_price REAL,
            low_price REAL, close_price REAL,
            volume INTEGER
        );
        INSERT INTO stock_prices
        VALUES ('ABC', '2024-01-01', 10, 12, 9, 11, 100);

        CREATE TABLE sectors(company_id TEXT);
        INSERT INTO sectors VALUES ('ABC');

        CREATE TABLE peer_groups(company_id TEXT);
        INSERT INTO peer_groups VALUES ('ABC');

        CREATE TABLE etl_load_audit(
            table_name TEXT, row_count INTEGER
        );
        INSERT INTO etl_load_audit VALUES ('companies', 1);
    """)

    conn.commit()
    conn.close()

    summary, issues = run_validation(
        db,
        tmp_path / "output"
    )

    assert len(summary) == 16

    assert (
        tmp_path / "output" / "validation_summary.csv"
    ).exists()

    assert (
        tmp_path / "output" / "validation_failures.csv"
    ).exists()
