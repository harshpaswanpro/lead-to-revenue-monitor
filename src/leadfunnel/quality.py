"""Data checks. A failed check stops the run; a warning is reported and the run continues."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import duckdb

from .config import Config


@dataclass(frozen=True)
class Check:
    name: str
    status: str  # pass, warn or fail
    count: int
    detail: str

    def as_dict(self) -> dict:
        return asdict(self)


def run_checks(con: duckdb.DuckDBPyConnection, cfg: Config) -> list[Check]:
    def one(sql: str) -> int:
        return int(con.execute(sql).fetchall()[0][0] or 0)

    def hard(name: str, bad: int, text: str) -> Check:
        return Check(name, "fail" if bad else "pass", bad, f"{bad:,} {text}")

    def share(name: str, bad: int, total: int, limit: float, text: str) -> Check:
        value = bad / total if total else 0.0
        return Check(name, "warn" if value > limit else "pass", bad,
                     f"{bad:,} of {total:,} {text} ({value:.1%}, limit {limit:.0%})")

    q = cfg.quality
    leads, deals = one("select count(*) from stg_leads"), one("select count(*) from stg_deals")
    early = one("select count(*) from quarantine")
    return [
        hard("tables_not_empty", int(leads == 0) + int(deals == 0), "empty tables"),
        hard("unique_lead_id", leads - one("select count(distinct lead_id) from stg_leads"),
             "duplicate lead ids"),
        hard("one_deal_per_lead", deals - one("select count(distinct lead_id) from stg_deals"),
             "leads with more than one deal"),
        hard("deal_has_a_lead", one(
            "select count(*) from stg_deals where lead_id not in (select lead_id from stg_leads)"),
             "deals without a matching lead"),
        hard("dates_present", one("select count(*) from stg_leads where lead_date is null")
             + one("select count(*) from stg_deals where won_at is null"), "missing dates"),
        hard("no_negative_revenue", one("select count(*) from stg_orders where revenue < 0"),
             "orders below zero"),
        Check("deal_after_first_contact", "warn" if early else "pass", early,
              f"{early:,} deal(s) dated before the lead, moved to quarantine.csv"),
        share("source_filled_in", one("select count(*) from stg_leads where source_blank"), leads,
              q["max_blank_source_share"], "leads have a blank source"),
        share("source_known", one("select count(*) from stg_leads where source = 'unknown'"), leads,
              q["max_unknown_source_share"], "leads cannot be traced to a source"),
        share("segment_filled_in", one("select count(*) from stg_deals where segment is null"), deals,
              q["max_blank_segment_share"], "deals have no segment"),
        share("declared_revenue_filled_in", one(
            "select count(*) from stg_deals where coalesce(declared_monthly_revenue, 0) = 0"), deals,
              q["max_zero_declared_revenue_share"], "deals declare zero monthly revenue"),
    ]
