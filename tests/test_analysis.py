import pandas as pd
import pytest

from leadfunnel.analysis import explain_change, weekly_alerts, wilson
from leadfunnel.backtest import backtest
from leadfunnel.config import ConfigError, load_config

SETTINGS = {"baseline_weeks": 8, "min_baseline_weeks": 4, "min_leads": 50, "z_limit": 2.0}


def weeks(won, leads=300):
    return pd.DataFrame({"lead_week": pd.date_range("2018-01-01", periods=len(won), freq="7D"),
                         "leads": leads, "won_fast": won})


def test_wilson_matches_a_published_example():
    low, high = wilson(81, 263)   # Newcombe (1998): 0.2553 to 0.3662
    assert (round(low, 4), round(high, 4)) == (0.2553, 0.3662)


def test_wilson_handles_zero_wins_and_zero_leads():
    assert wilson(0, 20)[0] == 0 and wilson(0, 20)[1] > 0.1
    assert wilson(0, 0) == (0.0, 1.0)


def test_steady_weeks_raise_nothing():
    assert set(weekly_alerts(weeks([30] * 10), SETTINGS)["status"]) == {"no baseline yet", "normal"}


def test_drop_is_flagged_and_does_not_lower_the_next_baseline():
    result = weekly_alerts(weeks([30, 30, 30, 30, 8, 8]), SETTINGS)
    assert list(result["status"][-2:]) == ["low", "low"]
    assert result["expected"].iloc[-1] == pytest.approx(0.1)


def test_small_weeks_are_not_judged():
    assert weekly_alerts(weeks([3] * 6, leads=20), SETTINGS)["status"].eq("too few leads").all()


def test_change_adds_up_even_when_a_source_appears_or_disappears():
    before = pd.DataFrame({"source": ["a", "b"], "leads": [100, 100], "won": [20, 5]})
    after = pd.DataFrame({"source": ["a", "c"], "leads": [50, 150], "won": [10, 3]})
    result = explain_change(before, after, "source")
    assert result["total"].sum() == pytest.approx(13 / 200 - 25 / 200)


def test_pure_mix_shift_has_no_rate_effect():
    before = pd.DataFrame({"source": ["a", "b"], "leads": [100, 100], "won": [20, 10]})
    after = pd.DataFrame({"source": ["a", "b"], "leads": [50, 150], "won": [10, 15]})
    result = explain_change(before, after, "source")
    assert result["rate"].sum() == pytest.approx(0)
    assert result["mix"].sum() == pytest.approx(-0.025)


def test_backtest_false_alarms_are_rare_and_big_drops_are_caught():
    result = backtest(weeks([30] * 15), SETTINGS, drops=(0.0, 0.6), runs=150).set_index("drop")["flagged_low"]
    assert result[0.0] < 0.08
    assert result[0.6] > 0.80


def test_config_rejects_missing_sections_and_reversed_dates(tmp_path):
    bad = tmp_path / "config.yml"
    bad.write_text("paths: {}\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="missing"):
        load_config(bad)
    bad.write_text("paths: {}\nalerts: {}\nquality: {}\nwindows: {first_lead_date: 2018-05-01, "
                   "last_lead_date: 2018-01-01, last_order_date: 2018-08-31}\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="after"):
        load_config(bad)
