
"""Sprint 1 ETL-02: Data Quality Validation Engine."""

from __future__ import annotations

import argparse
import csv
import math
import re
import sqlite3

from pathlib import Path
from datetime import datetime


RULES = [
    ("DQ01", "Required company_id", "ERROR"),
    ("DQ02", "Company ID exists in master", "ERROR"),
    ("DQ03", "Required reporting period", "ERROR"),
    ("DQ04", "Valid reporting period format", "ERROR"),
    ("DQ05", "Duplicate company-period keys", "WARNING"),
    ("DQ06", "Conflicting duplicate records", "WARNING"),
    ("DQ07", "Required numeric values", "WARNING"),
    ("DQ08", "Numeric values are finite", "ERROR"),
    ("DQ09", "Balance sheet reconciliation", "WARNING"),
    ("DQ10", "Cash flow reconciliation", "WARNING"),
    ("DQ11", "Stock prices are positive", "ERROR"),
    ("DQ12", "OHLC relationships are valid", "WARNING"),
    ("DQ13", "Trading volume is non-negative", "ERROR"),
    ("DQ14", "Market capitalization is positive", "WARNING"),
    ("DQ15", "Sector and peer references resolve", "ERROR"),
    ("DQ16", "ETL audit counts match", "ERROR"),
]


def run_validation(db_path, output_dir, tolerance=1.0):

    db_path = Path(db_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    issues = []

    summaries = {
        rid: {
            "rule_id": rid,
            "rule_name": name,
            "severity": severity,
            "checked": 0,
            "failed": 0
        }
        for rid, name, severity in RULES
    }

    def add(rule, table, rowid, company, period, detail):
        s = summaries[rule]
        s["failed"] += 1

        issues.append({
            "rule_id": rule,
            "rule_name": s["rule_name"],
            "severity": s["severity"],
            "table_name": table,
            "row_id": rowid,
            "company_id": company,
            "period": period,
            "details": detail
        })

    def checked(rule, count=1):
        summaries[rule]["checked"] += count

    def rows(table):
        return conn.execute(
            f'SELECT rowid AS _rid, * FROM "{table}"'
        ).fetchall()

    def val(row, column):
        return row[column] if column in row.keys() else None

    master = {
        r[0]
        for r in conn.execute("SELECT id FROM companies")
        if r[0] not in (None, "")
    }

    time_tables = {
        "balancesheet": "year",
        "cashflow": "year",
        "profitandloss": "year",
        "financial_ratios": "year",
        "market_cap": "year",
        "documents": "year",
        "stock_prices": "date"
    }

    # DQ01-DQ04
    for table, period_column in time_tables.items():

        for row in rows(table):

            company = val(row, "company_id")
            period = val(row, period_column)

            checked("DQ01")
            if company is None or str(company).strip() == "":
                add("DQ01", table, row["_rid"], company, period,
                    "Missing company_id")

            checked("DQ02")
            if company not in master:
                add("DQ02", table, row["_rid"], company, period,
                    "Company ID not found in master")

            checked("DQ03")
            if period is None or str(period).strip() == "":
                add("DQ03", table, row["_rid"], company, period,
                    "Missing reporting period")

            checked("DQ04")

            if period is not None:

                p = str(period).strip()

                if period_column == "year":
                    valid = (
                        bool(re.search(r"(19|20)\d{2}", p))
                        or p.upper() == "TTM"
                        or bool(re.fullmatch(r"[A-Za-z]{3}-\d{2}", p))
                    )
                else:
                    try:
                        datetime.fromisoformat(p[:10])
                        valid = True
                    except ValueError:
                        valid = False

                if not valid:
                    add("DQ04", table, row["_rid"], company, period,
                        "Unsupported reporting period format")

    # DQ05-DQ06
    for table, period_column in time_tables.items():

        groups = conn.execute(
            f'''
            SELECT company_id, "{period_column}", COUNT(*) AS n
            FROM "{table}"
            GROUP BY company_id, "{period_column}"
            HAVING COUNT(*) > 1
            '''
        ).fetchall()

        checked(
            "DQ05",
            conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        )

        for group in groups:

            company, period, count = group

            add(
                "DQ05", table, "", company, period,
                f"{count} records share company-period key"
            )

            records = conn.execute(
                f'''
                SELECT * FROM "{table}"
                WHERE company_id IS ?
                AND "{period_column}" IS ?
                ''',
                (company, period)
            ).fetchall()

            comparable = [
                tuple(record[k] for k in record.keys()
                      if k not in ("id", "_source_file",
                                   "_source_row_number"))
                for record in records
            ]

            checked("DQ06")

            if len(set(comparable)) > 1:
                add(
                    "DQ06", table, "", company, period,
                    "Conflicting duplicate records require review"
                )

    # DQ07-DQ08
    required_numeric = {
        "balancesheet": ["total_assets", "total_liabilities"],
        "profitandloss": ["sales", "net_profit"],
        "cashflow": [
            "operating_activity",
            "investing_activity",
            "financing_activity",
            "net_cash_flow"
        ],
        "stock_prices": [
            "open_price", "high_price", "low_price", "close_price"
        ],
        "market_cap": ["market_cap_crore"]
    }

    for table, columns in required_numeric.items():

        for row in rows(table):

            for column in columns:

                value = val(row, column)
                checked("DQ07")

                if value is None:
                    add("DQ07", table, row["_rid"],
                        val(row, "company_id"),
                        val(row, "year") or val(row, "date"),
                        f"{column} is null")

                else:
                    checked("DQ08")

                    try:
                        finite = math.isfinite(float(value))
                    except (TypeError, ValueError):
                        finite = False

                    if not finite:
                        add("DQ08", table, row["_rid"],
                            val(row, "company_id"),
                            val(row, "year") or val(row, "date"),
                            f"{column} is not finite")

    # DQ09: Balance sheet
    for row in rows("balancesheet"):

        checked("DQ09")

        assets = val(row, "total_assets")
        liabilities = val(row, "total_liabilities")

        if assets is not None and liabilities is not None:

            difference = float(assets) - float(liabilities)

            if abs(difference) > tolerance:
                add(
                    "DQ09", "balancesheet", row["_rid"],
                    val(row, "company_id"), val(row, "year"),
                    f"Assets-liabilities difference: {difference}"
                )

    # DQ10: Cash flow
    for row in rows("cashflow"):

        checked("DQ10")

        values = [
            val(row, column)
            for column in (
                "operating_activity",
                "investing_activity",
                "financing_activity",
                "net_cash_flow"
            )
        ]

        if all(value is not None for value in values):

            calculated = sum(float(x) for x in values[:3])
            difference = calculated - float(values[3])

            if abs(difference) > tolerance:
                add(
                    "DQ10", "cashflow", row["_rid"],
                    val(row, "company_id"), val(row, "year"),
                    f"Cash flow difference: {difference}"
                )

    # DQ11-DQ13: Stock prices
    for row in rows("stock_prices"):

        company = val(row, "company_id")
        period = val(row, "date")

        for column in (
            "open_price", "high_price",
            "low_price", "close_price"
        ):

            checked("DQ11")
            value = val(row, column)

            if value is not None and float(value) <= 0:
                add(
                    "DQ11", "stock_prices", row["_rid"],
                    company, period,
                    f"{column} must be positive"
                )

        checked("DQ12")

        o, h, l, c = [
            val(row, x)
            for x in (
                "open_price", "high_price",
                "low_price", "close_price"
            )
        ]

        if all(x is not None for x in (o, h, l, c)):

            if (
                float(h) < max(float(o), float(c), float(l))
                or float(l) > min(float(o), float(c), float(h))
            ):
                add(
                    "DQ12", "stock_prices", row["_rid"],
                    company, period,
                    "Invalid OHLC relationship"
                )

        checked("DQ13")
        volume = val(row, "volume")

        if volume is not None and float(volume) < 0:
            add(
                "DQ13", "stock_prices", row["_rid"],
                company, period,
                "Negative trading volume"
            )

    # DQ14: Market cap
    for row in rows("market_cap"):

        checked("DQ14")
        value = val(row, "market_cap_crore")

        if value is not None and float(value) <= 0:
            add(
                "DQ14", "market_cap", row["_rid"],
                val(row, "company_id"), val(row, "year"),
                "Market cap must be positive"
            )

    # DQ15: Sector and peer references
    for table in ("sectors", "peer_groups"):

        for row in rows(table):

            checked("DQ15")
            company = val(row, "company_id")

            if company not in master:
                add(
                    "DQ15", table, row["_rid"],
                    company, None,
                    "Company ID not found in master"
                )

    # DQ16: ETL audit
    audit = conn.execute(
        "SELECT table_name, row_count FROM etl_load_audit"
    ).fetchall()

    checked("DQ16", len(audit))

    for record in audit:

        table = record["table_name"]

        actual = conn.execute(
            f'SELECT COUNT(*) FROM "{table}"'
        ).fetchone()[0]

        if actual != record["row_count"]:
            add(
                "DQ16", table, "", None, None,
                f"Audit={record['row_count']}, actual={actual}"
            )

    conn.close()

    # Export validation failures
    with (output_dir / "validation_failures.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "rule_id", "rule_name", "severity",
                "table_name", "row_id", "company_id",
                "period", "details"
            ]
        )

        writer.writeheader()
        writer.writerows(issues)

    # Export validation summary
    with (output_dir / "validation_summary.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "rule_id", "rule_name", "severity",
                "checked", "failed", "passed"
            ]
        )

        writer.writeheader()

        for summary in summaries.values():
            writer.writerow({
                **summary,
                "passed": summary["checked"] - summary["failed"]
            })

    return summaries, issues


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--db", default="db/nifty100.db")
    parser.add_argument("--output-dir", default="output")
    parser.add_argument("--tolerance", type=float, default=1.0)

    args = parser.parse_args()

    summary, issues = run_validation(
        args.db,
        args.output_dir,
        args.tolerance
    )

    print(f"Rules executed: {len(summary)}")
    print(f"Total issues: {len(issues)}")

    for result in summary.values():
        print(
            result["rule_id"],
            result["rule_name"],
            "Failures:", result["failed"]
        )

    print("Validation reports generated successfully.")


if __name__ == "__main__":
    main()
