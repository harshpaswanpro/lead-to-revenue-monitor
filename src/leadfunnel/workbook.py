"""Excel report. Every number on the report sheets is a live formula over the Leads sheet."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

from .config import Config
from .quality import Check

HEAD = PatternFill("solid", fgColor="1F3A5F")
INPUT = PatternFill("solid", fgColor="FFF2CC")
RED = PatternFill("solid", bgColor="F8CBAD")

LEADS_SQL = """
select left(lead_id, 10) as lead_id, lead_date, lead_month, source, left(landing_page, 8) as landing_page,
       won::int as won, won_fast::int as won_30d,
       case when won then days_to_win end as days_to_win,
       case when won then coalesce(segment, 'not recorded') end as segment,
       case when won then left(sales_rep, 8) end as sales_rep,
       (won and first_sale_date is not null)::int as sold,
       case when won then revenue_total else 0 end as revenue
from mart_leads where in_scope order by lead_date, lead_id
"""


def _header(ws, row: int, names: list[str]) -> None:
    for i, name in enumerate(names, 1):
        c = ws.cell(row, i, name)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HEAD
        c.alignment = Alignment(wrap_text=True, vertical="center")


def _widths(ws, widths: list[int]) -> None:
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _title(ws, text: str, note: str) -> None:
    ws["A1"], ws["A2"] = text, note
    ws["A1"].font, ws["A2"].font = Font(bold=True, size=14), Font(italic=True, color="666666")


def write_workbook(con: duckdb.DuckDBPyConnection, cfg: Config, checks: list[Check],
                   reports: dict[str, pd.DataFrame], path: Path) -> None:
    leads = con.execute(LEADS_SQL).df()
    for col in ("lead_date", "lead_month"):
        leads[col] = pd.to_datetime(leads[col]).dt.date
    leads = leads.astype(object).where(leads.notna(), None)
    last = len(leads) + 1
    cols = {name: f"Leads!${get_column_letter(i)}$2:${get_column_letter(i)}${last}"
            for i, name in enumerate(leads.columns, 1)}

    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    _title(ws, "Lead-to-revenue summary",
           f"Leads from {cfg.windows['first_lead_date']} to {cfg.windows['last_lead_date']}. "
           "Revenue in Brazilian reais.")
    rows = [
        ("Leads", f"=COUNTA({cols['lead_id']})", "#,##0"),
        ("Deals won within 90 days", f"=SUM({cols['won']})", "#,##0"),
        ("Lead-to-deal conversion", "=B5/B4", "0.0%"),
        ("Deals with a first sale", f"=SUM({cols['sold']})", "#,##0"),
        ("Share of deals that sold", "=B7/B5", "0.0%"),
        ("Revenue", f"=SUM({cols['revenue']})", "#,##0"),
        ("Revenue per deal", "=B9/B5", "#,##0"),
        ("Median days from lead to deal", f"=MEDIAN({cols['days_to_win']})", "0"),
        ("Revenue with no known source", f'=SUMIFS({cols["revenue"]},{cols["source"]},"unknown")/B9', "0.0%"),
        ("Revenue from the largest seller", f"=MAX({cols['revenue']})/B9", "0.0%"),
    ]
    for i, (label, formula, fmt) in enumerate(rows, 4):
        ws.cell(i, 1, label)
        ws.cell(i, 2, formula).number_format = fmt
    _widths(ws, [36, 16, 4, 36, 16])

    ws["D3"] = "What if the latest month had converted better?"
    ws["D3"].font = Font(bold=True)
    months = len(reports["by_month"])
    ws["D4"], ws["E4"] = "Target conversion (type here)", f"=Monthly!E{3 + months - 1}"
    ws["D5"], ws["E5"] = "Actual, latest month", f"=Monthly!E{3 + months}"
    ws["D6"], ws["E6"] = "Extra deals", f"=MAX(0,(E4-E5)*Monthly!B{3 + months})"
    ws["D7"], ws["E7"] = "Extra revenue at the average per deal", "=E6*B10"
    ws["E4"].fill = INPUT
    for cell, fmt in (("E4", "0.0%"), ("E5", "0.0%"), ("E6", "0"), ("E7", "#,##0")):
        ws[cell].number_format = fmt

    ws = wb.create_sheet("Monthly")
    _title(ws, "By month of first contact", "Won = within 90 days, so every month had the same time to close.")
    _header(ws, 3, ["Month", "Leads", "Won in 30 days", "Won in 90 days", "Conversion", "Change vs previous month"])
    for i, month in enumerate(reports["by_month"]["lead_month"], 4):
        ws.cell(i, 1, pd.Timestamp(month).date()).number_format = "mmm yyyy"
        ws.cell(i, 2, f"=COUNTIFS({cols['lead_month']},A{i})")
        ws.cell(i, 3, f"=SUMIFS({cols['won_30d']},{cols['lead_month']},A{i})")
        ws.cell(i, 4, f"=SUMIFS({cols['won']},{cols['lead_month']},A{i})")
        ws.cell(i, 5, f"=IF(B{i}=0,0,D{i}/B{i})").number_format = "0.0%"
        if i > 4:
            ws.cell(i, 6, f"=E{i}-E{i - 1}").number_format = "+0.0%;-0.0%"
    _widths(ws, [14, 10, 16, 16, 12, 18])

    ws = wb.create_sheet("By source")
    _title(ws, "By lead source", "Small sources swing a lot: read the low and high columns first.")
    _header(ws, 3, ["Source", "Leads", "Won", "Conversion", "Low (95%)", "High (95%)", "Sold", "Revenue",
                    "Revenue per lead"])
    for i, source in enumerate(reports["by_source"]["source"], 4):
        ws.cell(i, 1, source)
        ws.cell(i, 2, f"=COUNTIFS({cols['source']},A{i})")
        for c, name in ((3, "won"), (7, "sold"), (8, "revenue")):
            ws.cell(i, c, f"=SUMIFS({cols[name]},{cols['source']},A{i})").number_format = "#,##0"
        ws.cell(i, 4, f"=C{i}/B{i}")
        mid, half = f"(D{i}+1.96^2/(2*B{i}))", f"1.96*SQRT(D{i}*(1-D{i})/B{i}+1.96^2/(4*B{i}^2))"
        ws.cell(i, 5, f"=MAX(0,({mid}-{half})/(1+1.96^2/B{i}))")
        ws.cell(i, 6, f"=MIN(1,({mid}+{half})/(1+1.96^2/B{i}))")
        ws.cell(i, 9, f"=H{i}/B{i}").number_format = "#,##0"
        for c in (4, 5, 6):
            ws.cell(i, c).number_format = "0.0%"
    _widths(ws, [20, 10, 10, 12, 11, 11, 10, 12, 12])

    ws = wb.create_sheet("Week checker")
    _title(ws, "Is this week's conversion unusual?", "Type into the yellow cells. Uses the same test as the alert.")
    fill = [("Leads this week", 303), ("Won within 30 days", 14), ("Leads in earlier weeks", 2241),
            ("Won in earlier weeks", 224), ("Limit (standard errors)", cfg.alerts["z_limit"])]
    alerts = reports["weekly_alerts"]
    low = alerts[alerts["status"] == "low"]
    if len(low):
        r = low.iloc[0]
        fill[0], fill[1] = ("Leads this week", int(r.leads)), ("Won within 30 days", int(r.won_fast))
        fill[2], fill[3] = ("Leads in earlier weeks", int(r.base_leads)), ("Won in earlier weeks", int(r.base_won))
    for i, (label, value) in enumerate(fill, 4):
        ws.cell(i, 1, label)
        ws.cell(i, 2, value).fill = INPUT
    for i, (label, formula, fmt) in enumerate([
        ("Conversion this week", "=B5/B4", "0.0%"), ("Expected", "=B7/B6", "0.0%"),
        ("Standard errors away", "=(B9-B10)/SQRT((B5+B7)/(B4+B6)*(1-(B5+B7)/(B4+B6))*(1/B4+1/B6))", "0.00"),
        ("Result", '=IF(B11<-B8,"LOW: investigate",IF(B11>B8,"HIGH: find out why","Normal"))', "General"),
    ], 9):
        ws.cell(i, 1, label)
        ws.cell(i, 2, formula).number_format = fmt
    _widths(ws, [28, 22])

    ws = wb.create_sheet("Data checks")
    _title(ws, "Data checks on this run", "A fail stops the report. A warning is reported and the run continues.")
    _header(ws, 3, ["Check", "Status", "Rows", "Detail"])
    for i, c in enumerate(checks, 4):
        for j, v in enumerate((c.name, c.status, c.count, c.detail), 1):
            ws.cell(i, j, v)
    ws.conditional_formatting.add(f"B4:B{3 + len(checks)}", CellIsRule(operator="equal", formula=['"warn"'], fill=RED))
    _widths(ws, [30, 10, 10, 80])

    ws = wb.create_sheet("Leads")
    _header(ws, 1, list(leads.columns))
    for row in leads.itertuples(index=False):
        ws.append(list(row))
    table = Table(displayName="LeadsTable", ref=f"A1:{get_column_letter(len(leads.columns))}{last}")
    table.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False)
    ws.add_table(table)
    ws.freeze_panes = "A2"
    _widths(ws, [13, 12, 12, 18, 14, 7, 9, 12, 26, 12, 7, 12])
    wb.save(path)
