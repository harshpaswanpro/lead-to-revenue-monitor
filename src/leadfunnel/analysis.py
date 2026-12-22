"""Statistics that are clearer in Python than in SQL: ranges, alerts, and what drove a change."""

from __future__ import annotations

import math

import pandas as pd


def wilson(won: int, leads: int, z: float = 1.96) -> tuple[float, float]:
    """95% range for a conversion rate. Behaves well for small groups, unlike p +/- 2se."""
    if leads == 0:
        return 0.0, 1.0
    p = won / leads
    mid = (p + z * z / (2 * leads)) / (1 + z * z / leads)
    half = z * math.sqrt(p * (1 - p) / leads + z * z / (4 * leads**2)) / (1 + z * z / leads)
    return max(0.0, mid - half), min(1.0, mid + half)


def add_ranges(df: pd.DataFrame) -> pd.DataFrame:
    bounds = [wilson(int(w), int(n)) for w, n in zip(df["won"], df["leads"], strict=True)]
    return df.assign(low=[b[0] for b in bounds], high=[b[1] for b in bounds])


def weekly_alerts(weeks: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Compare each week with the pooled weeks before it.

    Weeks already flagged are left out of later baselines, so one bad week
    does not hide the next. Both groups' sampling error is counted.
    """
    out, clean = [], []
    for row in weeks.itertuples(index=False):
        leads, won = int(row.leads), int(row.won_fast)
        base = clean[-settings["baseline_weeks"]:]
        base_leads, base_won = sum(b[0] for b in base), sum(b[1] for b in base)
        status, expected, z = "no baseline yet", float("nan"), float("nan")
        if leads < settings["min_leads"]:
            status = "too few leads"
        elif len(base) >= settings["min_baseline_weeks"]:
            expected = base_won / base_leads
            pooled = (base_won + won) / (base_leads + leads)
            se = math.sqrt(pooled * (1 - pooled) * (1 / leads + 1 / base_leads))
            z = (won / leads - expected) / se if se else 0.0
            status = "low" if z < -settings["z_limit"] else "high" if z > settings["z_limit"] else "normal"
        if status in ("normal", "no baseline yet"):
            clean.append((leads, won))
        out.append({"lead_week": row.lead_week, "leads": leads, "won_fast": won,
                    "conversion": won / leads if leads else 0.0,
                    "base_leads": base_leads, "base_won": base_won,
                    "expected": expected, "z": z, "status": status})
    return pd.DataFrame(out)


def explain_change(before: pd.DataFrame, after: pd.DataFrame, key: str) -> pd.DataFrame:
    """Split a change in overall conversion into mix and rate, by group.

    mix  = the share of leads coming from this group moved
    rate = this group converts better or worse than before
    The two columns add up exactly to the total change.
    """
    b, a = before.set_index(key)[["leads", "won"]], after.set_index(key)[["leads", "won"]]
    groups = b.index.union(a.index)
    b, a = b.reindex(groups, fill_value=0), a.reindex(groups, fill_value=0)
    share_b, share_a = b.leads / b.leads.sum(), a.leads / a.leads.sum()
    rate_b, rate_a = b.won / b.leads.where(b.leads > 0), a.won / a.leads.where(a.leads > 0)
    rate_b, rate_a = rate_b.fillna(rate_a), rate_a.fillna(rate_b)
    overall = (b.won.sum() / b.leads.sum() + a.won.sum() / a.leads.sum()) / 2
    out = pd.DataFrame({
        "leads_before": b.leads, "leads_after": a.leads,
        "rate_before": rate_b, "rate_after": rate_a,
        "mix": (share_a - share_b) * ((rate_a + rate_b) / 2 - overall),
        "rate": (rate_a - rate_b) * (share_a + share_b) / 2,
    })
    out["total"] = out["mix"] + out["rate"]
    return out.sort_values("total").rename_axis(key).reset_index()
