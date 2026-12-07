"""The three rules of the original post, on synthetic prices."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import strategies as S  # noqa: E402

DAYS = pd.bdate_range("2000-01-03", periods=400)


def series(values) -> pd.Series:
    return pd.Series(np.asarray(values, float), DAYS[:len(values)])


def test_sma200_rising_and_falling():
    up = S.sma200(series(np.linspace(100, 200, 400)), "QLD", "ZROZ")
    assert (up.loc[DAYS[:199], "ZROZ"] == 1).all() and (up.loc[DAYS[199:], "QLD"] == 1).all()
    down = S.sma200(series(np.linspace(200, 100, 400)), "QLD", "ZROZ")
    assert (down["ZROZ"] == 1).all() and (down.sum(axis=1) == 1).all()


def test_vote_counts():
    px = series(np.linspace(100, 200, 400))
    votes = S.votes(px)
    assert list(votes.columns) == ["sma200", "sma50", "vol21", "ar1_30"]
    assert votes.iloc[-1][["sma200", "sma50", "vol21"]].all()


def test_vote2_needs_two_votes():
    rng = np.random.default_rng(0)
    calm_up = series(100 * np.exp(np.cumsum(0.002 + rng.normal(0, 0.001, 400))))
    assert S.vote2(calm_up, "QLD", "ZROZ").iloc[-1]["QLD"] == 1
    wild_down = series(100 * np.exp(np.cumsum(-0.002 + np.tile([0.05, -0.05], 200))))
    assert S.vote2(wild_down, "QLD", "ZROZ").iloc[-1]["ZROZ"] == 1


def test_vote2_rule_against_the_vote_table():
    rng = np.random.default_rng(1)
    px = series(100 * np.exp(np.cumsum(rng.normal(0.0005, 0.02, 400))))
    w, v = S.vote2(px, "QLD", "ZROZ"), S.votes(px)
    assert ((v.sum(axis=1) >= 2) == (w["QLD"] == 1)).all()
    assert (w.loc[DAYS[:21], "ZROZ"] == 1).all()  # warmup: no vote is computable yet, a missing vote counts as off


def test_hfea_weights_and_quarter_ends():
    w = S.hfea(DAYS)
    assert (w["UPRO"] == 0.55).all() and (w["TMF"] == 0.45).all()
    q = S.quarter_ends(pd.bdate_range("2024-01-01", "2024-12-31"))
    assert [d.strftime("%Y-%m-%d") for d in q] == ["2024-03-29", "2024-06-28", "2024-09-30", "2024-12-31"]


def test_d_plus_1():
    w = S.sma200(series(np.linspace(100, 200, 400)), "QLD", "ZROZ")
    d1 = S.d_plus_1(w, "ZROZ")
    assert d1.iloc[1:].equals(w.iloc[:-1].set_axis(w.index[1:]))
    assert d1.iloc[0].to_dict() == {"QLD": 0.0, "ZROZ": 1.0}
