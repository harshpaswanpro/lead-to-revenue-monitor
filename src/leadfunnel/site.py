"""The interactive page: one HTML file with its data inside, so it opens without a server."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pandas as pd

from .config import Config

TEMPLATE = Path(__file__).with_name("leads_template.html")


def page_data(con: duckdb.DuckDBPyConnection, cfg: Config, r: dict[str, pd.DataFrame]) -> dict:
    sources = list(r["by_source"]["source"])
    leads = con.execute(
        "select lead_date, source, won, days_to_win, first_sale_date is not null as sold, revenue_total "
        "from mart_leads where in_scope order by lead_date, lead_id").fetchall()
    first = pd.Timestamp(cfg.windows["first_lead_date"])
    return {
        "first": first.date().isoformat(),
        "window": int(cfg.windows["report_days"]),
        "alertDays": int(cfg.windows["alert_days"]),
        "alerts": cfg.alerts,
        "sources": sources,
        "valued": list(r["source_without_top_seller"]["source"]),
        # day of the lead, source, days to win (-1 = not won), revenue (-1 = no sale)
        "leads": [[(pd.Timestamp(day) - first).days, sources.index(source), int(days) if won else -1,
                   round(float(revenue or 0), 2) if won and sold else -1]
                  for day, source, won, days, sold, revenue in leads],
        "weeks": [[pd.Timestamp(w.lead_week).date().isoformat(), int(w.leads), int(w.won_fast)]
                  for w in r["weekly_alerts"].itertuples()],
    }


def write_site(con: duckdb.DuckDBPyConnection, cfg: Config, r: dict[str, pd.DataFrame], path: Path) -> None:
    text = json.dumps(page_data(con, cfg, r), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/null", text), encoding="utf-8")
