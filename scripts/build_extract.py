"""Rebuild data/seller_orders.csv from the full Olist e-commerce files.

The two order files are 33 MB, and this project only needs orders from sellers
who came through the marketing funnel. Usage:

    python scripts/build_extract.py path/to/folder/with/olist/csvs
"""

import sys
from pathlib import Path

import duckdb

raw = Path(sys.argv[1])
data = Path(__file__).resolve().parents[1] / "data"
con = duckdb.connect()
con.read_csv(str(raw / "olist_order_items_dataset.csv")).create("items")
con.read_csv(str(raw / "olist_orders_dataset.csv")).create("orders")
con.read_csv(str(data / "olist_closed_deals_dataset.csv")).create("deals")
con.execute("""
    create table extract as
    select i.seller_id, i.order_id, o.order_purchase_timestamp as ordered_at,
           o.order_status as status, round(sum(i.price), 2) as revenue
    from items i
    join orders o using (order_id)
    where i.seller_id in (select seller_id from deals)
    group by all
    order by ordered_at, order_id, seller_id
""")
con.execute(f"copy extract to '{(data / 'seller_orders.csv').as_posix()}' (header)")
print(con.execute("select count(*), count(distinct seller_id), sum(revenue) from extract").fetchall()[0])
