"""Collect every result once, and write a short report a manager can read."""

from __future__ import annotations

import duckdb
import pandas as pd

from .analysis import add_ranges, explain_change, weekly_alerts
from .config import Config
from .pipeline import reports as sql_reports
from .quality import Check


def month_groups(con: duckdb.DuckDBPyConnection, month, key: str) -> pd.DataFrame:
    if key not in {"source", "landing_page"}:
        raise ValueError(f"cannot group by {key}")
    return con.execute(
        f"select {key}, count(*) as leads, count(*) filter (where won) as won "
        "from mart_leads where in_scope and lead_month = $month group by 1",
        {"month": pd.Timestamp(month).date()}).df()


def collect(con: duckdb.DuckDBPyConnection, cfg: Config) -> dict[str, pd.DataFrame]:
    r = sql_reports(con)
    r["by_source"] = add_ranges(r["by_source"])
    r["by_landing_page"] = add_ranges(r["by_landing_page"])
    r["weekly_alerts"] = weekly_alerts(r.pop("by_week"), cfg.alerts)
    months = r["by_month"]["lead_month"]
    if len(months) >= 2:
        r["latest_change"] = explain_change(
            month_groups(con, months.iloc[-2], "source"), month_groups(con, months.iloc[-1], "source"), "source")
    return r


def weekly_report(r: dict[str, pd.DataFrame], checks: list[Check]) -> str:
    f, top = r["funnel"].iloc[0], r["concentration"].iloc[0]
    src = r["by_source"].set_index("source")
    lines = [
        "# Lead funnel report", "",
        f"- **{f.leads:,.0f} leads**, {f.won:,.0f} won within 90 days ({f.won / f.leads:.1%}).",
        f"- {f.sold:,.0f} of those deals ({f.sold / f.won:.0%}) have made a sale, worth {f.revenue:,.0f} reais.",
    ]
    if "unknown" in src.index:
        lines.append(f"- {src.loc['unknown', 'revenue'] / f.revenue:.0%} of revenue has no known lead source.")
    lines += [f"- One seller brings {top.top_1_share:.1%} of revenue, and the top ten bring "
              f"{top.top_10_share:.0%}.", ""]

    hits = r["weekly_alerts"].query("status in ('low', 'high')")
    lines += ["## Weeks to look into", ""]
    lines += [f"- **{pd.Timestamp(h.lead_week):%d %b %Y}: {h.status}.** {h.conversion:.1%} won within 30 days, "
              f"{h.expected:.1%} expected ({h.leads} leads)." for h in hits.itertuples()] or ["- None."]

    if "latest_change" in r:
        m, c = r["by_month"], r["latest_change"]
        a, b = m.iloc[-2], m.iloc[-1]
        lines += ["", "## Latest month against the one before", "",
                  (f"Conversion went from {a.conversion:.1%} to {b.conversion:.1%}. Changes in lead mix explain "
                  f"{c['mix'].sum() * 100:+.1f} points and changes in how each source converts explain "
                  f"{c['rate'].sum() * 100:+.1f} points.")]
    warn = [c for c in checks if c.status == "warn"]
    lines += ["", "## Data to fix", ""] + ([f"- {c.detail}." for c in warn] or ["- Nothing."])
    return "\n".join(lines) + "\n"
