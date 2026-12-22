"""Load the CSV files, check them, and build the reporting tables in DuckDB."""

from __future__ import annotations

import logging
from importlib import resources

import duckdb
import pandas as pd

from .config import Config
from .quality import Check, run_checks

log = logging.getLogger(__name__)

EXPECTED = {
    "leads": {"mql_id", "first_contact_date", "landing_page_id", "origin"},
    "deals": {"mql_id", "seller_id", "sdr_id", "sr_id", "won_date", "business_segment",
              "lead_type", "declared_monthly_revenue"},
    "orders": {"seller_id", "order_id", "ordered_at", "status", "revenue"},
}


class DataError(RuntimeError):
    """The input files cannot be trusted enough to report on."""


def _sql(name: str) -> str:
    return resources.files("leadfunnel").joinpath("sql", name).read_text(encoding="utf-8")


def named_queries(name: str = "03_reports.sql") -> dict[str, str]:
    parts = _sql(name).split("-- name: ")[1:]
    return {p.split("\n", 1)[0].strip(): p.split("\n", 1)[1].strip().rstrip(";") for p in parts}


def load_raw(con: duckdb.DuckDBPyConnection, cfg: Config) -> None:
    for name, columns in EXPECTED.items():
        path = cfg.path(name)
        if not path.exists():
            raise DataError(f"{path.name} not found in {path.parent}. See data/README.md.")
        con.read_csv(str(path), header=True).create(f"raw_{name}")
        found = {r[0] for r in con.execute(f"describe raw_{name}").fetchall()}
        if columns - found:
            raise DataError(f"{path.name} is missing columns: {', '.join(sorted(columns - found))}")
        rows = con.execute(f"select count(*) from raw_{name}").fetchall()[0][0]
        log.info("loaded %s: %s rows", name, f"{rows:,}")


def build(cfg: Config) -> tuple[duckdb.DuckDBPyConnection, list[Check]]:
    """Return a connection holding the reporting tables, plus the data checks."""
    con = duckdb.connect()
    load_raw(con, cfg)
    con.execute(_sql("01_staging.sql"))

    checks = run_checks(con, cfg)
    for c in checks:
        log.log(logging.INFO if c.status == "pass" else logging.WARNING,
                "check %-28s %-4s %s", c.name, c.status, c.detail)
    failed = [c for c in checks if c.status == "fail"]
    if failed:
        raise DataError("stopped before reporting: " + "; ".join(f"{c.name} ({c.detail})" for c in failed))

    w = cfg.windows
    con.execute(_sql("02_marts.sql"), {
        "alert_days": w["alert_days"], "report_days": w["report_days"],
        "revenue_days": w["revenue_days"], "first_lead_date": w["first_lead_date"],
        "last_lead_date": w["last_lead_date"], "last_order_date": w["last_order_date"],
    })
    return con, checks


def reports(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    return {name: con.execute(sql).df() for name, sql in named_queries().items()}
