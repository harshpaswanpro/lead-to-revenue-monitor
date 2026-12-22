"""Hand-checked cases for the rules that are easy to get wrong."""

import pandas as pd
import pytest

from leadfunnel.pipeline import DataError, build, reports

from .conftest import DEALS, LEADS, ORDERS


def lead(con, lead_id):
    return con.execute("select * from mart_leads where lead_id = $i", {"i": lead_id}).df().iloc[0]


def test_cancelled_and_late_orders_are_not_revenue(small):
    con, _ = build(small())
    assert lead(con, "a").revenue_total == 150   # not the cancelled 999, nor the order after the cut-off


def test_revenue_window_stops_after_90_days(small):
    con, _ = build(small())
    assert lead(con, "a").revenue_window == 100


def test_deal_after_90_days_is_not_won(small):
    con, _ = build(small())
    row = lead(con, "b")
    assert row.won_ever and not row.won
    assert row.source == "unknown"


def test_impossible_deal_is_quarantined_but_the_lead_stays(small):
    con, checks = build(small())
    assert con.execute("select lead_id from quarantine").fetchall() == [("c",)]
    assert not lead(con, "c").won_ever
    assert {c.name: c.status for c in checks}["deal_after_first_contact"] == "warn"


def test_leads_before_deal_tracking_are_out_of_scope(small):
    con, _ = build(small())
    assert not lead(con, "e").in_scope
    assert reports(con)["funnel"].iloc[0].leads == 4


@pytest.mark.parametrize(("files", "message"), [
    ({"leads": LEADS + "a,2018-01-09,p1,social\n"}, "unique_lead_id"),
    ({"deals": DEALS + "zzz,s9,x,r1,2018-02-01 10:00:00,pet,industry,0\n"}, "deal_has_a_lead"),
    ({"deals": DEALS + "a,s8,x,r1,2018-02-01 10:00:00,pet,industry,0\n"}, "one_deal_per_lead"),
    ({"orders": ORDERS + "s1,o5,2018-02-01 09:00:00,delivered,-5\n"}, "no_negative_revenue"),
    ({"leads": LEADS.replace("origin", "channel")}, "missing columns: origin"),
])
def test_bad_data_stops_the_run(small, files, message):
    with pytest.raises(DataError, match=message):
        build(small(**files))


def test_real_totals_match_an_independent_pandas_count(real):
    """Recalculate the headline numbers without DuckDB."""
    cfg, con, _ = real
    leads = pd.read_csv(cfg.path("leads"), parse_dates=["first_contact_date"])
    deals = pd.read_csv(cfg.path("deals"), parse_dates=["won_date"])
    orders = pd.read_csv(cfg.path("orders"), parse_dates=["ordered_at"])
    m = leads[leads.first_contact_date.between("2018-01-01", "2018-05-31")].merge(deals, on="mql_id", how="left")
    days = (m.won_date.dt.normalize() - m.first_contact_date).dt.days
    won = m[days.between(0, 90)]
    o = orders[~orders.status.isin(["canceled", "unavailable"]) & (orders.ordered_at < "2018-09-01")]
    o = o.merge(won[["seller_id", "won_date"]], on="seller_id")
    o = o[o.ordered_at >= o.won_date]
    funnel = reports(con)["funnel"].iloc[0]
    assert (funnel.leads, funnel.won, funnel.sold) == (len(m), len(won), o.seller_id.nunique())
    assert funnel.revenue == pytest.approx(o.revenue.sum(), abs=0.01)
