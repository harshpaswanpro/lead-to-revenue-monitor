"""How far can the weekly alert be trusted? Test it on weeks where the answer is known.

Uses the real weekly lead counts. Wins are drawn at a steady rate, so any alert
is false. The same weeks are then redrawn with a known drop, to see how often
the alert catches it.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .analysis import weekly_alerts


def backtest(weeks: pd.DataFrame, settings: dict, drops=(0.0, 0.2, 0.4, 0.6),
             runs: int = 400, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    leads = weeks["leads"].to_numpy()
    rate = weeks["won_fast"].sum() / leads.sum()
    first = settings["min_baseline_weeks"]
    # Drop one week at a time, always one with a full enough baseline and enough leads.
    testable = [i for i in range(first, len(leads)) if leads[i] >= settings["min_leads"]]
    rows = []
    for drop in drops:
        low = 0
        for _ in range(runs):
            week = int(rng.choice(testable))
            p = np.full(len(leads), rate)
            p[week] = rate * (1 - drop)
            result = weekly_alerts(weeks.assign(won_fast=rng.binomial(leads, p)), settings)
            low += result.loc[week, "status"] == "low"
        rows.append({"drop": drop, "flagged_low": low / runs, "runs": runs})
    return pd.DataFrame(rows)
