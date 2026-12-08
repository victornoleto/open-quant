"""The helpers of run.py on synthetic curves (no market store)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import run  # noqa: E402

DAYS = pd.bdate_range("1999-12-31", periods=1500)
CASH = pd.Series(np.cumprod(np.full(len(DAYS), 1.0001)), DAYS)


def walk(seed: int, scale: float = 0.008) -> pd.Series:
    return pd.Series(100 * np.cumprod(1 + np.random.default_rng(seed).normal(0.0004, scale, len(DAYS))), DAYS)


def test_within_uses_the_registered_tolerance_and_skips_missing_cells():
    got = {"cagr": 0.1300, "max_drawdown": -0.30, "sharpe": 0.80}
    assert run.within(got, (0.1320, -0.33, None)) == {"cagr": True, "max_drawdown": False}
    assert run.within(got, (0.1340, -0.31, 0.83)) == {"cagr": False, "max_drawdown": True, "sharpe": True}


def test_simulate_weights_restores_the_target_each_month_and_costs_money():
    funds = pd.DataFrame({"GDE": walk(1), "RSST": walk(2), "ZROZ": walk(3)})
    w = {"GDE": 0.5, "RSST": 0.25, "ZROZ": 0.25}
    free, paid = run.simulate_weights(w, funds, 0.0), run.simulate_weights(w, funds, 0.0005)
    assert paid.iloc[-1] < free.iloc[-1] and len(free) == len(funds)
    assert run.simulate_weights(w, funds, 0.0, d1=True).iloc[-1] != free.iloc[-1]


def test_head_adds_calmar_and_gross():
    eq = walk(4)
    h = run.head(eq, CASH, "GH")
    assert h["calmar"] == pytest.approx(h["cagr"] / abs(h["max_drawdown"])) and h["gross"] == pytest.approx(1.65)
    assert "gross" not in run.head(eq, CASH)


def test_stress_returns_from_the_close_of_the_first_day_and_none_when_the_curve_starts_later():
    eq = pd.Series(np.arange(1.0, len(DAYS) + 1), DAYS)
    out = run.stress_returns(eq)
    assert out["dot-com"] == pytest.approx(eq.loc[:"2002-10-09"].iloc[-1] / eq.loc[:"2000-03-24"].iloc[-1] - 1)
    assert run.stress_returns(eq.loc["2001-01-02":])["dot-com"] is None


def test_plateau_summary_names_the_core_and_the_best_node():
    nodes = pd.DataFrame(run.C.simplex(0.05))
    nodes["sharpe"] = 0.5
    nodes.loc[[10, 20, 30], "sharpe"] = [0.7, 0.69, 0.67]                # 95% of 0.7 is 0.665: three nodes
    core = (nodes[["GDE", "RSST", "ZROZ"]] - pd.Series(run.C.WEIGHTS["CORE"])).abs().sum(axis=1).idxmin()
    nodes.loc[core, "sharpe"] = 0.3
    out = run.plateau_summary(nodes)
    assert out["max"] == 0.7 and out["plateau_n"] == 3 and not out["core_in"] and out["core_ratio"] == pytest.approx(0.3 / 0.7)
    assert out["argmax"] == {k: nodes.loc[10, k] for k in ("GDE", "RSST", "ZROZ")}


def test_margin_summary_calls_a_deep_drop_and_leaves_a_calm_path_alone():
    calm = pd.Series(100 * np.cumprod(np.r_[1.0, np.full(399, 1.0003)]), DAYS[:400])
    crash = calm.copy()
    crash.iloc[200:] = crash.iloc[200:] * 0.55 / crash.iloc[200] * crash.iloc[199]        # a 45% one-day fall
    fin = pd.Series(0.0001, calm.index)
    cash = CASH.loc[calm.index]
    out = run.margin_book_summary({"GH": calm, "BAL": crash, "MF": calm}, fin, cash, 0.0005)
    assert out["calls"]["GH"]["1.75"]["0.5"]["path"]["call_date"] is None
    called = out["calls"]["BAL"]["1.75"]["0.5"]
    assert called["path"]["call_date"] == str(crash.index[200].date()) and called["heuristic_called"]
    assert out["accounts"]["GH"]["1.0"]["gross"] == pytest.approx(1.65) and out["worst_month_drop"]["BAL"] < -0.4


def test_plain_turns_numpy_and_dates_into_json_types():
    out = run._plain({"a": np.float64(1.5), "b": [np.int64(2), (np.bool_(True),)], 3: pd.Timestamp("2020-01-02").date()})
    assert out == {"a": 1.5, "b": [2, [True]], "3": "2020-01-02"}
