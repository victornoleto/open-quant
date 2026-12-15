"""Tests of study portfolio/007's own helpers (src/account.py) on synthetic data: offline, no database."""

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import account as A  # noqa: E402

BARS = {"monthly_corr_min": 0.80, "abs_cagr_diff_max": 0.03, "abs_mdd_diff_max": 0.15}
TH = {"dd_slack": 0.03, "p_min": 0.95}


def test_underwater_of_a_v_curve():
    idx = pd.bdate_range("2021-01-04", periods=7)
    u = pd.Series([1.0, 1.2, 1.0, 0.9, 1.1, 1.2, 1.3], idx)
    w = A.underwater(u)
    assert w["share_of_time"] == pytest.approx(3 / 7)          # sessions 2, 3 and 4 are under the peak of 1.2
    assert w["longest_days"] == (idx[5] - idx[1]).days        # from the peak to the session that gets back to it


def test_underwater_still_under_at_the_end_counts_to_the_end():
    idx = pd.bdate_range("2021-01-04", periods=4)
    w = A.underwater(pd.Series([1.0, 2.0, 1.5, 1.8], idx))
    assert w["longest_days"] == (idx[3] - idx[1]).days and w["share_of_time"] == pytest.approx(0.5)


def test_turnover_is_traded_value_over_mean_equity_per_year():
    idx = pd.bdate_range("2021-01-04", periods=253)
    ledger = pd.DataFrame({"date": [idx[0], idx[100]], "value": [1000.0, -500.0]})
    run = SimpleNamespace(ledger=ledger, equity=pd.Series(1000.0, idx))
    assert A.turnover(run) == pytest.approx(1.5)             # 1,500 traded over a mean of 1,000, in one year


def test_proxy_check_passes_a_copy_and_fails_noise():
    idx = pd.bdate_range("2000-01-03", "2010-12-31")
    r = pd.Series(np.random.default_rng(0).normal(0.0004, 0.01, len(idx)), idx)
    ok = A.proxy_check(r, r, BARS)
    assert ok["passes"] and ok["corr"] == pytest.approx(1.0) and ok["te"] == pytest.approx(0.0, abs=1e-12)
    noise = pd.Series(np.random.default_rng(1).normal(0.0004, 0.01, len(idx)), idx)
    bad = A.proxy_check(noise, r, BARS)
    assert not bad["passes"] and bad["corr"] < 0.8 and set(bad) >= {"d_cagr", "d_mdd", "from", "to", "months"}


def test_proxy_check_reads_only_the_overlap():
    idx = pd.bdate_range("2000-01-03", "2004-12-31")
    r = pd.Series(0.001, idx)
    out = A.proxy_check(r, r.loc["2002":], BARS)
    assert out["from"] == "2002-01-01" and out["d_cagr"] == pytest.approx(0.0)


def test_window_starts_are_first_sessions_of_months_that_fit():
    idx = pd.bdate_range("1988-01-04", "2026-11-06")
    w = A.window_starts(idx, 10, idx[-1])
    assert w[0] == (pd.Timestamp("1988-01-04"), pd.Timestamp("1997-12-31"))
    assert all(s.day <= 3 for s, _ in w[1:])                      # the panel itself opens on 1988-01-04
    assert w[-1][0] == pd.Timestamp("2016-11-01")               # 2016-11-01 + 10 y = 2026-11-01, inside
    assert len(w) == 12 * 28 + 11


def test_quantiles():
    q = A.quantiles(np.arange(101.0))
    assert q == {"p5": 5.0, "p25": 25.0, "p50": 50.0, "p75": 75.0, "p95": 95.0}


def _rows():
    return {"d5": {"long_cagr": 0.20, "long_dd": -0.40, "real_dd": -0.30, "p_vs_current": None},
            "x": {"long_cagr": 0.22, "long_dd": -0.431, "real_dd": -0.30, "p_vs_current": 0.99},
            "y": {"long_cagr": 0.21, "long_dd": -0.42, "real_dd": -0.32, "p_vs_current": 0.90}}


def test_choose_keeps_the_current_rule_when_the_best_admissible_is_not_significant():
    out = A.choose(_rows(), "d5", TH)
    assert out["admissible"] == ["d5", "y"]                     # x is 3.1 points deeper on LONG
    assert out["best"] == "y" and out["winner"] == "d5" and out["kept_current"]


def test_choose_takes_a_significant_admissible_winner():
    rows = _rows()
    rows["y"]["p_vs_current"] = 0.97
    out = A.choose(rows, "d5", TH)
    assert out["winner"] == "y" and not out["kept_current"]
