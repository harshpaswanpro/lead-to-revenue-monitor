"""Static charts for the README and the weekly report."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

BLUE, GREY, RED, INK, SOFT = "#2a78d6", "#b9b8b2", "#c93434", "#1c1c1a", "#6b6a64"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
    "axes.spines.right": False, "axes.edgecolor": "#d5d4ce", "text.color": INK,
    "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.titlesize": 12,
    "axes.titlepad": 14, "savefig.dpi": 150, "savefig.bbox": "tight",
})


def _save(fig, path: Path) -> None:
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def by_source(df: pd.DataFrame, path: Path) -> None:
    d = df[df.leads >= 100].sort_values("conversion")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hlines(d.source, d.low * 100, d.high * 100, color=GREY, lw=3)
    ax.plot(d.conversion * 100, d.source, "o", color=BLUE, ms=9)
    for r in d.itertuples():
        ax.text(r.high * 100 + 0.5, r.source, f"{r.conversion:.1%}  ({r.leads:,} leads)", va="center", color=SOFT)
    ax.set(title="Lead-to-deal conversion by source", xlabel="Won within 90 days, % of leads (bar = 95% range)",
           xlim=(0, 30))
    ax.tick_params(length=0)
    _save(fig, path)


def weekly(df: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 4))
    x = pd.to_datetime(df.lead_week)
    ax.plot(x, df.conversion * 100, color=BLUE, lw=2, label="Actual")
    ax.plot(x, df.expected * 100, color=SOFT, lw=1.5, ls="--", label="Expected from earlier weeks")
    for status, colour, dy in (("low", RED, -16), ("high", INK, 10)):
        hit = df[df.status == status]
        ax.scatter(pd.to_datetime(hit.lead_week), hit.conversion * 100, color=colour, s=60, zorder=3)
        for r in hit.itertuples():
            ax.annotate(f"{r.conversion:.1%}", (pd.Timestamp(r.lead_week), r.conversion * 100),
                        xytext=(0, dy), textcoords="offset points", ha="center", color=colour)
    ax.set(title="Weekly alert: leads won within 30 days (red = unusually low)", ylabel="% of leads", ylim=(0, 18))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    ax.legend(frameon=False, loc="upper left")
    _save(fig, path)


def change(df: pd.DataFrame, title: str, path: Path) -> None:
    d = df.sort_values("total", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(d.source, d.rate * 100, color=BLUE, height=0.38, align="edge", label="Converts better or worse")
    ax.barh(d.source, d["mix"] * 100, color=GREY, height=-0.38, align="edge", label="Share of leads moved")
    ax.axvline(0, color=INK, lw=0.8)
    ax.set(title=title, xlabel="Change in overall conversion, percentage points")
    ax.tick_params(length=0)
    ax.legend(frameon=False, loc="lower left")
    _save(fig, path)


def top_seller(df: pd.DataFrame, path: Path) -> None:
    d = df.sort_values("revenue_per_lead")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hlines(d.source, d.without_top_seller, d.revenue_per_lead, color=GREY, lw=3)
    ax.plot(d.revenue_per_lead, d.source, "o", color=GREY, ms=9, label="All sellers")
    ax.plot(d.without_top_seller, d.source, "o", color=BLUE, ms=9, label="Without the largest seller")
    ax.set(title="Revenue per lead, with and without one large seller", xlabel="Brazilian reais per lead",
           xlim=(0, None))
    ax.tick_params(length=0)
    ax.legend(frameon=False, loc="lower right")
    _save(fig, path)
