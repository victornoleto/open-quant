"""The Adaptive Trend machine, its sizing, the TMF state and the account of study trend-sleeve/014 on synthetic data: offline, no store."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import adaptive as A  # noqa: E402

from oq_tools.signals.composite import dip_shield  # noqa: E402
from oq_tools.signals.trend import ma_signal, realized_vol  # noqa: E402


def walk(seed: int, n: int = 1600, drift: float = 0.0004, vol: float = 0.018) -> pd.Series:
    rng = np.random.default_rng(seed)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(drift, vol, n))), pd.bdate_range("2000-01-03", periods=n))


# ---------- the machine ----------

@pytest.mark.parametrize("seed", [1, 2, 3])
def test_without_the_roc_the_machine_is_dip_shield(seed):
    px = walk(seed)
    st = A.states(px, **{**A.DEFAULTS, "use_mom": False})
    ref = dip_shield(px, sma=200, band=0.03, rsi_len=10, rsi_buy=30, rising=50, stop=0.02)
    assert (st["trend"].to_numpy() == ref["trend"].to_numpy()).all()
    assert (st["dip"].to_numpy() == ref["dip"].to_numpy()).all()


def test_the_roc_gates_the_entry_and_forces_the_exit():
    # a slow climb: always above the band, but the 100-day return stays under 5% for most of it
    n = 700
    idx = pd.bdate_range("2000-01-03", periods=n)
    px = pd.Series(100 * np.exp(np.r_[np.zeros(300), np.linspace(0, 0.5, 400)] + 0.0001 * np.arange(n)), idx)
    st = A.states(px, **A.DEFAULTS)
    roc = px / px.shift(100) - 1
    sma = px.rolling(200).mean()
    on = st["trend"].to_numpy(bool)
    entry = np.flatnonzero(on)[0]
    assert roc.iloc[entry] > 0.05 and px.iloc[entry] > sma.iloc[entry] * 1.03
    assert not ((px > sma * 1.03) & (roc > 0.05)).iloc[:entry].any()
    # a fall of the ROC under -5% turns it off even above the SMA band
    px2 = px.copy()
    px2.iloc[600:] = px.iloc[600] * np.exp(-np.linspace(0, 0.08, n - 600))
    st2 = A.states(px2, **A.DEFAULTS)
    roc2 = px2 / px2.shift(100) - 1
    first_neg = int(np.flatnonzero((roc2 < -0.05).to_numpy())[0])
    assert st2["trend"].iloc[first_neg] == 0


def test_a_dip_converts_to_a_trend_and_is_stopped():
    px = walk(7, n=2500)
    st = A.states(px, **A.DEFAULTS)
    dip = st["dip"].to_numpy(bool)
    trend = st["trend"].to_numpy(bool)
    assert dip.any() and not (dip & trend).any()
    x = px.to_numpy()
    for t in np.flatnonzero(dip[1:] & ~dip[:-1]) + 1:               # each DIP entry
        e = x[t]
        k = t + 1
        while k < len(x) and dip[k]:
            assert x[k] / e - 1 > -0.02                                 # a stopped close is no longer a DIP
            k += 1


def test_sizing_by_hand():
    px = walk(4, n=900)
    p = A.DEFAULTS
    w = A.sizing(px, **p)
    v20, v200, v10 = (realized_vol(px, n) for n in (20, 200, 10))
    want = np.where(v20 <= np.maximum(0.20, v200.fillna(0.0)), 1.0, 0.5)
    want = np.where(v10 > 0.45, 0.0, want)
    want = np.where(v20.isna(), 1.0, want)
    assert np.allclose(w.to_numpy(), want)


def test_sizing_on_log_returns():
    px = walk(4, n=900)
    w = A.sizing(px, **{**A.DEFAULTS, "vol_log": True})
    v20, v200, v10 = (realized_vol(px, n, log=True) for n in (20, 200, 10))
    want = np.where(v20 <= np.maximum(0.20, v200.fillna(0.0)), 1.0, 0.5)
    want = np.where(v10 > 0.45, 0.0, want)
    want = np.where(v20.isna(), 1.0, want)
    assert np.allclose(w.to_numpy(), want)
    pan = A.sizing_panel(np.repeat(px.to_numpy()[:, None], 2, 1), [A.DEFAULTS, {**A.DEFAULTS, "vol_log": True}])
    assert np.array_equal(pan[:, 0], A.sizing(px, **A.DEFAULTS).to_numpy()) and np.array_equal(pan[:, 1], w.to_numpy())


def test_sizing_switches_off():
    px = walk(4, n=900)
    assert (A.sizing(px, **{**A.DEFAULTS, "use_size": False}) == 1.0).all()
    nc = A.sizing(px, **{**A.DEFAULTS, "use_crisis": False})
    assert set(np.unique(nc)) <= {0.5, 1.0}


def test_tmf_state_is_the_ma_band():
    px = walk(9, n=1200, vol=0.025)
    got = A.band_state(px, 200, 0.03)
    ref = ma_signal(px, 200, enter=0.03, exit=0.03)
    assert (got.to_numpy() == ref.to_numpy()).mean() > 0.999          # ma_signal turns off at the lower edge too: only an exact tie differs


def test_the_panel_is_the_series_column_by_column():
    cols = {f"c{i}": walk(20 + i).to_numpy() for i in range(4)}
    idx = walk(20).index
    px = pd.DataFrame(cols, idx)
    params = [A.DEFAULTS, {**A.DEFAULTS, "band": 0.0225, "rsi_buy": 37.5}, {**A.DEFAULTS, "sma": 150, "mom_n": 125, "crisis": 0.3375},
              {**A.DEFAULTS, "use_dip": False, "use_mom": False, "vol_s": 15}]
    panel = A.machine_panel(px.to_numpy(), params)
    for j, c in enumerate(px):
        one = A.machine(px[c], **params[j])
        assert np.array_equal(panel["fund"][:, j], one["fund"].to_numpy())
        assert np.array_equal(panel["state"][:, j], one["state"].to_numpy())


def test_warmup_hold():
    px = walk(5, n=400)
    m = A.machine(px, **{**A.DEFAULTS, "hold_warmup": True})
    assert (m["fund"].iloc[:199] == 1.0).all()
    m0 = A.machine(px, **A.DEFAULTS)
    assert (m0["fund"].iloc[:199] == 0.0).all()


def test_decided_weights_sum_to_one():
    px, tm = walk(1), walk(2, drift=0.0002)
    w = A.decided(A.machine(px, **A.DEFAULTS)["fund"], A.band_state(tm, 200, 0.03))
    assert np.allclose(w.sum(axis=1), 1.0, atol=1e-12)
    assert set(w.columns) == {"FUND", "TMF", "CASH"}
    w0 = A.decided(A.machine(px, **A.DEFAULTS)["fund"], A.band_state(tm, 200, 0.03), use_tmf=False)
    assert (w0["TMF"] == 0).all()


def test_no_look_ahead():
    px, tm = walk(11, n=1500), walk(12, n=1500)
    full = A.decided(A.machine(px, **A.DEFAULTS)["fund"], A.band_state(tm, 200, 0.03))
    rng = np.random.default_rng(0)
    for t in rng.integers(300, 1499, 8):
        cut = A.decided(A.machine(px.iloc[: t + 1], **A.DEFAULTS)["fund"], A.band_state(tm.iloc[: t + 1], 200, 0.03))
        assert cut.equals(full.iloc[: t + 1])


def test_oat_and_grid_counts():
    assert len(A.oat()) == 28 and len(A.factorial()) == 729
    distinct = {tuple(sorted(p.items())) for p in [*A.factorial().values(), *A.oat().values(), *A.ablations().values()]}
    assert len(distinct) == 751
    assert A.factorial()[A.cell_name(A.DEFAULTS)] == A.DEFAULTS
    assert A.oat()["rsi_len*0.75"]["rsi_len"] == 8 and A.oat()["rsi_len*1.25"]["rsi_len"] == 13 and A.oat()["rising*1.25"]["rising"] == 63


# ---------- the account ----------

def test_held_fund_at_the_close_is_the_fund():
    rng = np.random.default_rng(0)
    T = 300
    r = rng.normal(0.001, 0.02, (T, 1, 2))
    W = np.zeros((T, 1, 2))
    W[:, :, 0] = 1.0
    out = A.account(W, r, np.zeros((T, 1)), fill="close", delay=1, bp=0.001)
    assert np.allclose(out[2:, 0], r[2:, 0, 0])


def test_open_fill_is_the_007_filler():
    """One fund and cash: the account at the next open equals study trend-sleeve/007's `fill_returns` (OPEN)."""
    rng = np.random.default_rng(1)
    T = 400
    gap, intra = rng.normal(0, 0.01, T), rng.normal(0.0005, 0.015, T)
    rc = np.full(T, 0.0001)
    w = np.r_[np.ones(100), np.full(100, 0.5), np.zeros(100), np.ones(100)]
    W = np.stack([w, np.zeros(T)], axis=1)[:, None, :]
    G = np.stack([gap, np.zeros(T)], axis=1)[:, None, :]
    I = np.stack([intra, np.zeros(T)], axis=1)[:, None, :]
    got = A.account(W, None, rc[:, None], fill="open", delay=1, bp=0.001, gap=G, intra=I)[:, 0]
    a1, a2 = np.r_[w[0], w[:-1]], np.r_[w[0], w[0], w[:-2]]
    want = (1 + a2 * gap) * (1 + a1 * intra + (1 - a1) * rc) - 1 - 0.001 * np.abs(a1 - a2)
    want[0] = 0.0
    assert np.allclose(got, want, atol=1e-12)


def test_drift_only_trades_on_a_change():
    rng = np.random.default_rng(2)
    T = 200
    r = np.zeros((T, 1, 2))
    r[:, 0, 0] = rng.normal(0, 0.02, T)
    W = np.zeros((T, 1, 2))
    W[:, :, 0] = 0.5
    free = A.account(W, r, np.zeros((T, 1)), fill="close", delay=1, bp=0.001)
    drift = A.account(W, r, np.zeros((T, 1)), fill="close", delay=1, bp=0.001, drift=True)
    nav_drift = np.prod(1 + drift[:, 0])
    assert nav_drift == pytest.approx(0.5 * np.prod(1 + r[1:, 0, 0]) + 0.5, rel=1e-9)     # a 50/50 held from the first close, never rebalanced
    assert not np.allclose(free, drift)


def test_late_is_one_more_session():
    rng = np.random.default_rng(3)
    T = 300
    r = rng.normal(0, 0.02, (T, 1, 1))
    W = (rng.random((T, 1, 1)) > 0.5).astype(float)
    a = A.account(W, r, np.zeros((T, 1)), fill="close", delay=2, bp=0.0)
    b = A.account(np.r_[W[:1], W[:-1]], r, np.zeros((T, 1)), fill="close", delay=1, bp=0.0)
    assert np.allclose(a[3:], b[3:])


def test_stats():
    idx = pd.bdate_range("2000-01-03", periods=600)
    r = pd.Series(0.0005, idx)
    r.iloc[100] = -0.5
    s = A.stats(r)
    assert s["mdd"] == pytest.approx(-0.5, abs=1e-3)
    years = (idx[-1] - idx[0]).days / 365.25
    assert s["cagr"] == pytest.approx(((1.0005 ** 599) * 0.5) ** (1 / years) - 1, rel=1e-9)
