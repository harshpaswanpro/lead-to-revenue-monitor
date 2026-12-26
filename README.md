# Lead-to-Revenue Funnel Monitor

> **Why did fewer leads become customers?** Conversion fell from 12.6% to 8.4% in a month, and the mix of leads explains almost none of it.

Follows every marketing lead from first contact to deal, first sale and revenue. It checks the CRM data, flags weeks
when conversion drops, and shows which sources caused the change.

**Real data:** 8,000 anonymised leads and 842 deals from [Olist](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist),
a Brazilian online marketplace.

### [▶ Try it live](https://harshpaswanpro.github.io/lead-to-revenue-monitor/)

[![An observatory at night, under 5,998 stars](assets/sky.jpg)](https://harshpaswanpro.github.io/lead-to-revenue-monitor/)

The page is a mountain observatory at night, in 3D. **Every star is one real lead**, and the gold ones became customers.

- **Take the night watch.** Six real weeks pass over the open dome. Ring the bell when a week is too low or too high to
  be luck, then see whether the test agrees.
- **Walk outside** and regroup the stars by source, month or time to win. Point at one to read its story.
- **Cover the brightest star** and see how one customer changes the value of a whole source.
- **Try to fool the bell.** Drag any week up or down in the log book. The page runs the same test as the Python code.

![Inside the dome: one week of leads](assets/watch.jpg)
![Leads grouped by source](assets/source.jpg)
![One seller brings 17.5% of the revenue](assets/star.jpg)

The page is one file, [`docs/index.html`](docs/index.html), so it also works offline.

## What it found

Leads from January to May 2018. "Won" means the deal closed within 90 days.

| Leads | Deals won | Made a first sale | Revenue |
|---|---|---|---|
| 5,998 | 677 (11.3%) | 341 (50% of deals) | 648,037 reais |

1. **Conversion fell from 12.6% in April to 8.4% in May.** Changes in lead mix explain almost none of it (+0.1 points).
   Most sources converted worse at the same time (-4.4 points), so I would look at what happens after a lead arrives,
   such as follow-up or lead quality, before changing the channel budget. The data cannot say which one it was.
2. **32% of revenue has no known lead source.** These leads also convert best (19.6%), so fixing source tracking comes first.
3. **"Unknown" leads look twice as valuable as search leads, but one seller causes it.** That seller brings 17.5% of all
   revenue. Without it, unknown leads are worth 112 reais each, against 117 for organic search and 118 for paid search.
4. **Social and email bring many leads but few deals.** Social converts at 5.2% and email at 3.5%, against about 12% for search.
5. **Half of won deals had not made a sale by the end of August 2018.** Winning the deal is not the last step.

![Weekly alert](results/weekly_alert.png)
![What changed](results/latest_change.png)
![Revenue per lead](results/revenue_per_lead.png)

## Traps in this data

| Trap | What goes wrong | What I did |
|---|---|---|
| Deals were only recorded from December 2017 | 2017 leads seem to convert at about 3% | Start at January 2018 |
| Order data ends in August 2018 | Newer deals look like failures | Compare lead types only on deals with a full 90 days of orders |
| Later leads have less time to close | The latest months look worse | Give every lead the same 90 days |
| One deal is dated before its lead | Negative days to close | Move it to `quarantine.csv` and report a warning |

## How it works

```mermaid
flowchart LR
    A[CSV files] --> B[Data checks]
    B -->|a hard rule fails| X[Stop, exit code 1]
    B -->|pass or warn| C[SQL tables in DuckDB]
    C --> D[Alerts and change analysis]
    D --> E[Excel report]
    D --> F[Interactive page and dashboard]
    D --> G[Short written report]
```

| Part | File |
|---|---|
| Settings: dates, limits, windows | [`config.yml`](config.yml) |
| SQL: cleaning, one row per lead, report queries | [`src/leadfunnel/sql`](src/leadfunnel/sql) |
| 11 data checks | [`quality.py`](src/leadfunnel/quality.py) |
| Alerts, 95% ranges, what drove a change | [`analysis.py`](src/leadfunnel/analysis.py) |
| Excel report with live formulas | [`workbook.py`](src/leadfunnel/workbook.py), [open the file](results/lead_funnel_report.xlsx) |
| Interactive 3D page (three.js) | [`web/`](web) builds [`leads_template.html`](src/leadfunnel/leads_template.html), then [`site.py`](src/leadfunnel/site.py) adds the data |
| Streamlit dashboard | [`app.py`](app.py) |

Each run also writes `run_manifest.json`, with a fingerprint (SHA-256) of every input file and the result of every
check, so any number can be traced back to its data.

## How far to trust the alert

A week is flagged when its 30-day conversion is more than 2 standard errors from the 8 weeks before it. I tested this
on simulated weeks with the real lead counts, 400 runs each:

| Real drop in one week | How often it is flagged |
|---|---|
| None (false alarm) | 2.5% |
| 20% | 15% |
| 40% | 48% |
| 60% | 94% |

So a flag is worth looking into, but **a quiet week does not prove nothing is wrong**. About 270 leads a week is too few
to catch small drops, which is why the monthly comparison sits next to it.

## Run it

Needs Python 3.11 or newer. The data is included.

```bash
pip install -e ".[app,dev]"
leadfunnel run             # writes everything in results/ and docs/index.html
leadfunnel backtest        # the alert test above
streamlit run app.py       # dashboard
pytest                     # 27 tests
npm install && npm run build   # only after changing web/, then run leadfunnel again
```

`leadfunnel run --fail-on-alert` exits with code 2 when a week is flagged low, so a scheduler can notify someone. The
included GitHub Actions workflow runs the linter, the tests and the full pipeline on every push. A `Dockerfile` is
included for the dashboard.

To put the page online, turn on GitHub Pages for the `docs` folder (Settings, Pages, branch `main`, folder `/docs`).

To use another CRM export, rename its columns to match `EXPECTED` in `pipeline.py` and change the paths in `config.yml`.

## Limits

- There are no Meeting or Proposal stages in this data, so the funnel goes from lead straight to deal.
- A week can only be judged 30 days after it ends. The 90-day conversion rate needs 90 days.
- Revenue is item price only, without freight, returns or Olist's commission. It runs from each win to 31 August 2018,
  so earlier deals had more time to earn.
- Source differences are patterns, not proof. Moving budget should be tested first.
- I have not built the Docker image on my own machine.

## Credit

Data by Olist, CC BY-NC-SA 4.0: see [`data/README.md`](data/README.md). Code under the MIT licence.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.
