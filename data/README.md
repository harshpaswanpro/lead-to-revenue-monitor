# Data

Real, anonymised data published by **Olist** on Kaggle under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Non-commercial use only, with credit.

| File | What it is | Source |
|---|---|---|
| `olist_marketing_qualified_leads_dataset.csv` | 8,000 leads: date, landing page, source | [Marketing Funnel by Olist](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist) |
| `olist_closed_deals_dataset.csv` | 842 deals: won date, sales rep, segment | same |
| `seller_orders.csv` | 4,518 orders from the sellers who came through the funnel | **Changed by me**, from [Brazilian E-Commerce by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) |

`seller_orders.csv` joins two larger Olist files, keeps only sellers with a deal, and adds item prices up to one row
per order and seller. Freight is not included. It stays under the same licence. To rebuild it:

```bash
python scripts/build_extract.py path/to/folder/with/the/olist/csvs
```
