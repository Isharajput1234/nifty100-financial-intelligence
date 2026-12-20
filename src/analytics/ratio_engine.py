import argparse
import csv
import math
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

TABLES = (
    "profitandloss",
    "balancesheet",
    "cashflow",
    "financial_ratios",
    "market_cap",
)

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4,
    "may": 5, "jun": 6, "jul": 7, "aug": 8,
    "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def number(value):
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError):
        return None


def div(a, b):
    a, b = number(a), number(b)
    return a / b if a is not None and b not in (None, 0) else None


def pct(a, b):
    result = div(a, b)
    return result * 100 if result is not None else None


def period(value):
    """
    Normalize reporting periods without losing source information.
    """

    if value is None or not str(value).strip():
        return None, None, "INVALID", None

    raw = str(value).strip()

    # Trailing twelve months
    if raw.upper() == "TTM":
        return "TTM", None, "TTM", None

    # Half-year observation represented as 2024.5
    half_match = re.fullmatch(
        r"((?:19|20)\d{2})\.5",
        raw
    )

    if half_match:
        year = int(half_match.group(1))

        return (
            f"{year}-HALF",
            year,
            "PARTIAL",
            None
        )

    # Extended reporting period, e.g. Mar 2023 15
    extended_match = re.fullmatch(
        r"([A-Za-z]{3})[- /]+((?:19|20)\d{2}|\d{2})\s+(\d+)",
        raw
    )

    if extended_match:

        mon, yr, months = extended_match.groups()

        month = MONTHS.get(mon.lower())

        if not month:
            return "UNPARSED:" + raw, None, "INVALID", None

        year = int(yr)

        if year < 100:
            year += 2000 if year <= 49 else 1900

        months = int(months)

        if months > 12:

            return (
                f"{year:04d}-{month:02d}-{months}M",
                year,
                "EXTENDED",
                month
            )

        return "UNPARSED:" + raw, None, "INVALID", None

    # Standard month-year records
    match = re.fullmatch(
        r"([A-Za-z]{3})[- /]+((?:19|20)\d{2}|\d{2})(?:\s+(\d+)\s*[mM])?",
        raw
    )

    if match:

        mon, yr, suffix = match.groups()

        month = MONTHS.get(mon.lower())

        if not month:
            return "UNPARSED:" + raw, None, "INVALID", None

        year = int(yr)

        if year < 100:
            year += 2000 if year <= 49 else 1900

        if suffix:

            return (
                f"{year:04d}-{month:02d}-{int(suffix)}M",
                year,
                "PARTIAL",
                month
            )

        kind = "ANNUAL" if month == 3 else "DATED"

        return (
            f"{year:04d}-{month:02d}",
            year,
            kind,
            month
        )

    # Year-only observations
    match = re.fullmatch(r"((?:19|20)\d{2})", raw)

    if match:

        year = int(match.group(1))

        return f"FY{year}", year, "YEAR_ONLY", None

    return "UNPARSED:" + raw, None, "INVALID", None


def read_table(conn, table, exceptions):

    columns = [
        row[1]
        for row in conn.execute(f'PRAGMA table_info("{table}")')
    ]

    result = defaultdict(list)

    for record in conn.execute(f'SELECT * FROM "{table}"'):

        rec = dict(zip(columns, record))

        company_id = rec.get("company_id")

        pkey, fiscal_year, period_type, month = period(
            rec.get("year")
        )

        if not company_id or period_type == "INVALID":

            exceptions.append({
                "table": table,
                "company_id": company_id,
                "source_period": rec.get("year"),
                "period_key": pkey,
                "reason": "Invalid period or missing company_id",
                "details": "Source row retained in database",
            })

            continue

        rec["_period_key"] = pkey
        rec["_fiscal_year"] = fiscal_year
        rec["_period_type"] = period_type
        rec["_period_month"] = month

        result[(str(company_id), pkey)].append(rec)

    # Collapse exact duplicates only in memory.
    # Original database records remain unchanged.

    for key, records in list(result.items()):

        def signature(record):
            return tuple(
                (column, record.get(column))
                for column in sorted(record)
                if column not in {
                    "id",
                    "_source_file",
                    "_source_row_number",
                }
            )

        unique = {}

        for record in sorted(
            records,
            key=lambda x: (
                number(x.get("_source_row_number")) or 0,
                number(x.get("id")) or 0,
            ),
        ):
            unique.setdefault(signature(record), record)

        result[key] = list(unique.values())

        if len(records) != len(unique):

            exceptions.append({
                "table": table,
                "company_id": key[0],
                "source_period": records[0].get("year"),
                "period_key": key[1],
                "reason": "Exact duplicates collapsed in calculation",
                "details": (
                    f"{len(records) - len(unique)} duplicate rows; "
                    "source database unchanged"
                ),
            })

        if len(unique) > 1:

            exceptions.append({
                "table": table,
                "company_id": key[0],
                "source_period": records[0].get("year"),
                "period_key": key[1],
                "reason": "Ambiguous multiple distinct records",
                "details": (
                    f"{len(unique)} records retained separately; "
                    "no ordinal series matching"
                ),
            })

    return result


def one_or_none(records):

    if records and len(records) == 1:
        return records[0]

    return None


def match_cashflow_ratio(cf_records, ratio_records):
    """
    Match cashflow and ratio records only when CFO values
    uniquely identify a corresponding pair.
    """

    pairs = {}
    used = set()

    for cf_index, cf in enumerate(cf_records or []):

        cfo = number(cf.get("operating_activity"))

        if cfo is None:
            continue

        candidates = [
            ratio_index
            for ratio_index, ratio in enumerate(ratio_records or [])
            if ratio_index not in used
            and number(ratio.get("cash_from_operations_cr")) is not None
            and abs(
                number(ratio.get("cash_from_operations_cr")) - cfo
            ) <= 0.01
        ]

        if len(candidates) == 1:

            ratio_index = candidates[0]

            pairs[cf_index] = ratio_index
            used.add(ratio_index)

    return pairs


def build(db_path, output_dir):

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    exceptions = []

    conn = sqlite3.connect(db_path)

    try:

        data = {
            table: read_table(conn, table, exceptions)
            for table in TABLES
        }
        
        sector_map = dict(
            conn.execute(
                """
                SELECT company_id, broad_sector
                FROM sectors
                """
            ).fetchall()
        )


    finally:
        conn.close()

    keys = set()

    for table in (
        "profitandloss",
        "balancesheet",
        "cashflow",
        "financial_ratios",
    ):
        keys.update(data[table].keys())

    rows = []

    for company_id, pkey in sorted(keys):

        pl_list = data["profitandloss"].get(
            (company_id, pkey), []
        )

        bs_list = data["balancesheet"].get(
            (company_id, pkey), []
        )

        cf_list = data["cashflow"].get(
            (company_id, pkey), []
        )

        rr_list = data["financial_ratios"].get(
            (company_id, pkey), []
        )

        cf_to_ratio = match_cashflow_ratio(
            cf_list,
            rr_list,
        )

        ratio_to_cf = {
            ratio_index: cf_index
            for cf_index, ratio_index in cf_to_ratio.items()
        }

        # Build output anchors for distinct source records.

        anchors = []

        if len(pl_list) > 1:

            anchors.extend(
                ("profitandloss", i, record)
                for i, record in enumerate(pl_list)
            )

        if len(bs_list) > 1:

            anchors.extend(
                ("balancesheet", i, record)
                for i, record in enumerate(bs_list)
            )

        if len(cf_list) > 1:

            anchors.extend(
                ("cashflow", i, record)
                for i, record in enumerate(cf_list)
            )

        if len(rr_list) > 1:

            matched_ratio_indices = (
                set(cf_to_ratio.values())
                if len(cf_list) > 1
                else set()
            )

            anchors.extend(
                ("financial_ratios", i, record)
                for i, record in enumerate(rr_list)
                if i not in matched_ratio_indices
            )

        if not anchors:
            anchors = [("period", 0, {})]

        for anchor_table, anchor_index, anchor in anchors:

            pl = (
                pl_list[anchor_index]
                if anchor_table == "profitandloss"
                else one_or_none(pl_list)
            )

            bs = (
                bs_list[anchor_index]
                if anchor_table == "balancesheet"
                else one_or_none(bs_list)
            )

            cf = (
                cf_list[anchor_index]
                if anchor_table == "cashflow"
                else one_or_none(cf_list)
            )

            rr = (
                rr_list[anchor_index]
                if anchor_table == "financial_ratios"
                else one_or_none(rr_list)
            )

            # Join ambiguous cashflow and ratio rows only
            # when CFO values uniquely match.

            if anchor_table == "cashflow" and len(rr_list) > 1:

                ratio_index = cf_to_ratio.get(anchor_index)

                rr = (
                    rr_list[ratio_index]
                    if ratio_index is not None
                    else None
                )

            elif (
                anchor_table == "financial_ratios"
                and len(cf_list) > 1
            ):

                cf_index = ratio_to_cf.get(anchor_index)

                cf = (
                    cf_list[cf_index]
                    if cf_index is not None
                    else None
                )

            meta = (
                anchor
                if anchor
                else next(
                    (x for x in (pl, bs, cf, rr) if x),
                    {},
                )
            )

            fiscal_year = meta.get("_fiscal_year")
            period_type = meta.get("_period_type", "UNKNOWN")
            month = meta.get("_period_month")

            record_tag = (
                f"{anchor_table}:{anchor_index + 1}"
                if anchor_table != "period"
                else "UNAMBIGUOUS"
            )

            def v(record, column):

                if not record:
                    return None

                return number(record.get(column))

            sales = v(pl, "sales")
            expenses = v(pl, "expenses")
            operating_profit = v(pl, "operating_profit")
            net_profit = v(pl, "net_profit")

            interest = v(pl, "interest")

            broad_sector = sector_map.get(company_id)
            source_interest_coverage = v(rr, "interest_coverage")

            if broad_sector and broad_sector != "Financials":
                calculated_interest_coverage = div(
                    operating_profit, interest
                )
            else:
                calculated_interest_coverage = None
            
            depreciation = v(pl, "depreciation")
            eps = v(pl, "eps")

            assets = v(bs, "total_assets")
            liabilities = v(bs, "total_liabilities")

            equity_capital = v(bs, "equity_capital")
            reserves = v(bs, "reserves")

            equity = (
                equity_capital + reserves
                if equity_capital is not None
                and reserves is not None
                else None
            )

            borrowings = v(bs, "borrowings")
            fixed_assets = v(bs, "fixed_assets")

            cfo = v(cf, "operating_activity")
            investing = v(cf, "investing_activity")
            financing = v(cf, "financing_activity")
            net_cash = v(cf, "net_cash_flow")

            ratio_cfo = v(rr, "cash_from_operations_cr")

            if cfo is None:
                cfo = ratio_cfo

            free_cash_flow = v(rr, "free_cash_flow_cr")
            capex = v(rr, "capex_cr")

            # Cashflow formula validation.

            if all(
                x is not None
                for x in (cfo, investing, financing, net_cash)
            ):

                calculated_net_cash = (
                    cfo + investing + financing
                )

                if abs(calculated_net_cash - net_cash) > 1.0:

                    exceptions.append({
                        "table": "cashflow",
                        "company_id": company_id,
                        "source_period": pkey,
                        "period_key": pkey,
                        "reason": "Net cash flow formula discrepancy",
                        "details": (
                            f"reported={net_cash}; "
                            f"calculated={calculated_net_cash}; "
                            f"anchor={record_tag}"
                        ),
                    })

            # EBITDA approximation.
            # Gross profit is deliberately not inferred from expenses.

            ebitda = (
                operating_profit + depreciation
                if operating_profit is not None
                and depreciation is not None
                else None
            )

            row = {

                "company_id": company_id,
                "period_key": pkey,
                "fiscal_year": fiscal_year,
                "period_type": period_type,
                "period_month": month,
                "record_basis": record_tag,

                # Profit and Loss KPIs

                "sales_cr": sales,
                "expenses_cr": expenses,
                "operating_profit_cr": operating_profit,
                "net_profit_cr": net_profit,
                "eps": eps,
"operating_profit_margin_pct": pct(
    operating_profit, sales
),

"source_operating_profit_margin_pct": v(
    rr, "operating_profit_margin_pct"
),
                "net_profit_margin_pct": (
                    v(rr, "net_profit_margin_pct")
                    if v(rr, "net_profit_margin_pct") is not None
                    else pct(net_profit, sales)
                ),

                "return_on_equity_pct": (
                    v(rr, "return_on_equity_pct")
                    if v(rr, "return_on_equity_pct") is not None
                    else pct(net_profit, equity)
                ),

                "return_on_assets_pct": pct(net_profit, assets),

                "ebitda_cr": ebitda,
                "ebitda_margin_pct": pct(ebitda, sales),

               "broad_sector": broad_sector,

"interest_coverage": calculated_interest_coverage,

"source_interest_coverage": source_interest_coverage,
                "operating_expense_to_sales_pct": pct(
                    expenses, sales
                ),

                "other_income_to_sales_pct": pct(
                    v(pl, "other_income"), sales
                ),

                "interest_to_sales_pct": pct(
                    interest, sales
                ),

                "depreciation_to_sales_pct": pct(
                    depreciation, sales
                ),

                "effective_tax_rate_pct": v(
                    pl, "tax_percentage"
                ),

                # Balance Sheet KPIs

                "total_assets_cr": assets,
                "total_liabilities_cr": liabilities,
                "total_equity_cr": equity,
                "borrowings_cr": borrowings,

                "debt_to_equity": (
                    v(rr, "debt_to_equity")
                    if v(rr, "debt_to_equity") is not None
                    else div(borrowings, equity)
                ),

                "debt_to_assets": div(borrowings, assets),
                "equity_to_assets": div(equity, assets),

                "total_liabilities_to_assets": div(
                    liabilities, assets
                ),

                "borrowings_to_equity": div(
                    borrowings, equity
                ),

                "borrowings_to_assets": div(
                    borrowings, assets
                ),

                "reserves_to_equity_pct": pct(
                    reserves, equity
                ),

                "total_debt_cr": (
                    v(rr, "total_debt_cr")
                    if v(rr, "total_debt_cr") is not None
                    else borrowings
                ),

                "asset_turnover": (
                    v(rr, "asset_turnover")
                    if v(rr, "asset_turnover") is not None
                    else div(sales, assets)
                ),

                "fixed_asset_turnover": div(
                    sales, fixed_assets
                ),

                # Cashflow KPIs

                "operating_cash_flow_cr": cfo,
                "investing_cash_flow_cr": investing,
                "financing_cash_flow_cr": financing,
                "net_cash_flow_cr": net_cash,

                "free_cash_flow_cr": free_cash_flow,
                "capex_cr": capex,

                "cfo_to_net_profit": div(
                    cfo, net_profit
                ),

                "cfo_to_sales_pct": pct(
                    cfo, sales
                ),

                "free_cash_flow_margin_pct": pct(
                    free_cash_flow, sales
                ),

                "capex_to_sales_pct": pct(
                    capex, sales
                ),

                "net_cash_flow_to_sales_pct": pct(
                    net_cash, sales
                ),

                # Source financial ratios

                "eps_source_ratio": v(
                    rr, "earnings_per_share"
                ),

                "book_value_per_share": v(
                    rr, "book_value_per_share"
                ),

                "dividend_payout_pct": v(
                    rr, "dividend_payout_ratio_pct"
                ),

                # Market valuation is not guessed or joined by date.

                "market_cap_cr": None,
                "enterprise_value_cr": None,
                "pe_ratio": None,
                "pb_ratio": None,
                "ev_ebitda": None,
                "dividend_yield_pct": None,

                # CAGR fields

                "revenue_cagr_3y_pct": None,
                "revenue_cagr_5y_pct": None,
                "profit_cagr_3y_pct": None,
                "profit_cagr_5y_pct": None,
                "eps_cagr_3y_pct": None,
                "eps_cagr_5y_pct": None,
            }

            rows.append(row)

    # Keep market-cap observations separate.
    # No assumption about their exact financial statement date.

    for (company_id, pkey), records in sorted(
        data["market_cap"].items()
    ):

        for index, record in enumerate(records):

            market_row = {

                "company_id": company_id,
                "period_key": pkey,
                "fiscal_year": record["_fiscal_year"],
                "period_type": "YEAR_ONLY",
                "period_month": None,
                "record_basis": f"market_cap:{index + 1}",

            }

            for field in (
                "sales_cr",
                "expenses_cr",
                "operating_profit_cr",
                "net_profit_cr",
                "eps",
                "operating_profit_margin_pct",
                "net_profit_margin_pct",
                "return_on_equity_pct",
                "return_on_assets_pct",
                "ebitda_cr",
                "ebitda_margin_pct",
                "interest_coverage",
                "operating_expense_to_sales_pct",
                "other_income_to_sales_pct",
                "interest_to_sales_pct",
                "depreciation_to_sales_pct",
                "effective_tax_rate_pct",
                "total_assets_cr",
                "total_liabilities_cr",
                "total_equity_cr",
                "borrowings_cr",
                "debt_to_equity",
                "debt_to_assets",
                "equity_to_assets",
                "total_liabilities_to_assets",
                "borrowings_to_equity",
                "borrowings_to_assets",
                "reserves_to_equity_pct",
                "total_debt_cr",
                "asset_turnover",
                "fixed_asset_turnover",
                "operating_cash_flow_cr",
                "investing_cash_flow_cr",
                "financing_cash_flow_cr",
                "net_cash_flow_cr",
                "free_cash_flow_cr",
                "capex_cr",
                "cfo_to_net_profit",
                "cfo_to_sales_pct",
                "free_cash_flow_margin_pct",
                "capex_to_sales_pct",
                "net_cash_flow_to_sales_pct",
                "eps_source_ratio",
                "book_value_per_share",
                "dividend_payout_pct",
                "revenue_cagr_3y_pct",
                "revenue_cagr_5y_pct",
                "profit_cagr_3y_pct",
                "profit_cagr_5y_pct",
                "eps_cagr_3y_pct",
                "eps_cagr_5y_pct",
            ):
                market_row[field] = None

            market_row.update({

                "market_cap_cr": number(
                    record.get("market_cap_crore")
                ),

                "enterprise_value_cr": number(
                    record.get("enterprise_value_crore")
                ),

                "pe_ratio": number(
                    record.get("pe_ratio")
                ),

                "pb_ratio": number(
                    record.get("pb_ratio")
                ),

                "ev_ebitda": number(
                    record.get("ev_ebitda")
                ),

                "dividend_yield_pct": number(
                    record.get("dividend_yield_pct")
                ),
            })

            rows.append(market_row)

    # CAGR calculations:
    # Only March annual observations with unambiguous records.
    # No cross-series stitching.

    by_company_year = defaultdict(dict)

    for row in rows:

        if (
            row["period_type"] == "ANNUAL"
            and row["period_month"] == 3
            and row["record_basis"] == "UNAMBIGUOUS"
        ):

            by_company_year[row["company_id"]][
                row["fiscal_year"]
            ] = row

    for row in rows:

        if (
            row["period_type"] != "ANNUAL"
            or row["period_month"] != 3
            or row["record_basis"] != "UNAMBIGUOUS"
        ):
            continue

        history = by_company_year[row["company_id"]]
        year = row["fiscal_year"]

        calculations = [

            (3, "sales_cr", "revenue_cagr_3y_pct"),
            (5, "sales_cr", "revenue_cagr_5y_pct"),

            (3, "net_profit_cr", "profit_cagr_3y_pct"),
            (5, "net_profit_cr", "profit_cagr_5y_pct"),

            (3, "eps", "eps_cagr_3y_pct"),
            (5, "eps", "eps_cagr_5y_pct"),

        ]

        for years, source_field, target_field in calculations:

            old_record = history.get(year - years)

            current_value = number(
                row.get(source_field)
            )

            old_value = (
                number(old_record.get(source_field))
                if old_record
                else None
            )

            if (
                current_value is not None
                and old_value is not None
                and current_value > 0
                and old_value > 0
            ):

                row[target_field] = (
                    (current_value / old_value) ** (1 / years) - 1
                ) * 100

    # Export KPI output.

    if rows:

        fields = list(rows[0].keys())

    else:

        fields = [
            "company_id",
            "period_key",
            "fiscal_year",
            "period_type",
            "period_month",
            "record_basis",
        ]

    output_file = output_dir / "financial_kpis.csv"

    with output_file.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
        )

        writer.writeheader()
        writer.writerows(rows)

    # Export exceptions.

    exception_file = (
        output_dir / "ratio_engine_exceptions.csv"
    )

    exception_fields = [
        "table",
        "company_id",
        "source_period",
        "period_key",
        "reason",
        "details",
    ]

    with exception_file.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=exception_fields,
        )

        writer.writeheader()
        writer.writerows(exceptions)

    print("\nFinancial Ratio Engine completed.")
    print("----------------------------------")
    print("Companies:", len({
        row["company_id"] for row in rows
    }))
    print("Output records:", len(rows))
    print("KPI columns:", max(0, len(fields) - 6))
    print("Exceptions:", len(exceptions))
    print("\nOutput:", output_file.resolve())
    print("Exceptions:", exception_file.resolve())


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--db",
        default="nifty100-etl-sprint1-task1/db/nifty100.db",
    )

    parser.add_argument(
        "--output-dir",
        default="output",
    )

    args = parser.parse_args()

    build(
        args.db,
        args.output_dir,
    )
