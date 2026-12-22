from datetime import date
from pathlib import Path

import pytest

from leadfunnel.config import Config, load_config
from leadfunnel.pipeline import build

ROOT = Path(__file__).resolve().parents[1]

LEADS = """mql_id,first_contact_date,landing_page_id,origin
a,2018-01-02,p1,social
b,2018-01-02,p1,
c,2018-01-03,p2,email
d,2018-01-04,p2,email
e,2017-07-01,p2,email
"""
DEALS = """mql_id,seller_id,sdr_id,sr_id,won_date,business_segment,lead_type,declared_monthly_revenue
a,s1,x,r1,2018-01-10 10:00:00,pet,industry,0
b,s2,x,r1,2018-06-01 10:00:00,pet,industry,0
c,s3,x,r2,2018-01-01 10:00:00,pet,industry,0
"""
ORDERS = """seller_id,order_id,ordered_at,status,revenue
s1,o1,2018-01-20 09:00:00,delivered,100
s1,o2,2018-08-01 09:00:00,delivered,50
s1,o3,2018-01-21 09:00:00,canceled,999
s1,o4,2018-09-15 09:00:00,delivered,777
"""


@pytest.fixture(scope="session")
def real():
    cfg = load_config(ROOT / "config.yml")
    con, checks = build(cfg)
    return cfg, con, checks


@pytest.fixture
def small(tmp_path):
    """Build a tiny project where every answer can be worked out by hand."""
    def make(leads=LEADS, deals=DEALS, orders=ORDERS) -> Config:
        for name, text in (("leads", leads), ("deals", deals), ("orders", orders)):
            (tmp_path / f"{name}.csv").write_text(text, encoding="utf-8")
        return Config(
            tmp_path, {"leads": "leads.csv", "deals": "deals.csv", "orders": "orders.csv", "output": "out"},
            {"first_lead_date": date(2018, 1, 1), "last_lead_date": date(2018, 5, 31),
             "last_order_date": date(2018, 8, 31), "alert_days": 30, "report_days": 90, "revenue_days": 90},
            {"baseline_weeks": 8, "min_baseline_weeks": 4, "min_leads": 50, "z_limit": 2.0},
            {"max_blank_source_share": 0.02, "max_unknown_source_share": 0.1,
             "max_blank_segment_share": 0.02, "max_zero_declared_revenue_share": 0.5})
    return make
