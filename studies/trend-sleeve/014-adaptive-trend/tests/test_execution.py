"""Addendum 2: the 15:30 decision (`machine_at`, `band_state_at`) on synthetic prices; nothing reads the store."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import adaptive as A  # noqa: E402
import execution as E  # noqa: E402


@pytest.fixture(scope="module")
def px():
    rng = np.random.default_rng(7)
    r = rng.normal(0.0004, 0.018, 1500)
    r[600:640] -= 0.02                                      # a crash, so the dip, the stop and the crisis exit all fire
    return pd.Series(100 * np.exp(np.cumsum(r)), pd.bdate_range("2010-01-01", periods=1500))


@pytest.mark.parametrize("kw", [{}, {"vol_log": True}, {"use_mom": False}])
def test_at_the_close_it_is_the_machine(px, kw):
    a = A.machine(px, **kw)
    b = E.machine_at(px, px, **kw)
    assert (a["state"] == b["state"]).all() and np.allclose(a["fund"], b["fund"])


def test_the_states_fire(px):
    m = E.machine_at(px, px)
    assert {0, 1, 2} <= set(m["state"]) and m["stop_hit"].any() and m["crisis"].any()


def test_the_1530_decision_does_not_read_the_close_of_its_day(px):
    rng = np.random.default_rng(3)
    x = px * np.exp(rng.normal(0, 0.004, len(px)))
    base = E.machine_at(px, x)["fund"]
    for t in (400, 650, 1200):
        moved = px.copy()
        moved.iloc[t] *= 1.07
        got = E.machine_at(moved, x)["fund"]
        assert got.iloc[: t + 1].equals(base.iloc[: t + 1])


def test_band_state_at_the_close(px):
    assert E.band_state_at(px, px, 200, 0.03).equals(A.band_state(px, 200, 0.03).astype(np.int8))


def test_a_missing_1530_price_falls_back_to_the_close(px):
    x = px.copy()
    x.iloc[::3] = np.nan
    assert np.allclose(E.machine_at(px, x)["fund"].iloc[::3], E.machine_at(px, px.where(x.notna(), px))["fund"].iloc[::3])


def test_the_verdicts_are_the_ones_read_from_this_run():
    import json
    s = json.loads((Path(__file__).resolve().parents[1] / "results" / "execution.json").read_text())
    assert s["verdicts"] == {"H11": True, "H12": False, "H13": False, "H14": False, "H15": True}
    assert s["rulers"]["P_MAIN"]["D2_CLOSE"]["ADAPTIVE"]["decision"]["failed"] == ["gates"]
    assert s["intraday"]["sessions"] == 2752
