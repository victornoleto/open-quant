"""The leverage rules of the leveraged-VT study, on synthetic prices."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import leverage as L  # noqa: E402

DAYS = pd.bdate_range("2019-01-01", periods=700)


def levels(r: pd.Series, start: float = 100.0) -> pd.Series:
    return start * (1 + r.fillna(0)).cumprod()


def noise(seed: int, n: int = 700, scale: float = 0.01) -> pd.Series:
    return pd.Series(np.random.default_rng(seed).normal(0.0004, scale, n), DAYS[:n])


def test_letf_two_times_by_hand():
    # 2 x 1% - 1 x (0.02% + 0.50%/252) - 0.95%/252
    got = L.letf(pd.Series([0.01], DAYS[:1]), 2.0, pd.Series([0.0002], DAYS[:1]), spread=0.50, er=0.95)
    assert got.iloc[0] == pytest.approx(0.02 - (0.0002 + 0.005 / 252) - 0.0095 / 252)


def test_letf_matches_the_tools_formula_and_takes_the_er_out():
    r, fr = noise(1), pd.Series(0.00015, DAYS)
    from oq_tools.core.tickers import levered
    for lev in L.LEVERAGES:
        want = levered(r, lev, 1.0, 0.50, fr) - 0.95 / 100 / 252
        assert np.allclose(L.letf(r, lev, fr, spread=0.50, er=0.95), want)


def test_unit_leverage_borrows_nothing():
    r, fr = noise(2), pd.Series(0.0002, DAYS)
    assert np.allclose(L.letf(r, 1.0, fr, spread=0.50, er=0.0), r)


def test_cost_stress_multiplies_spread_and_er():
    r, fr = noise(3), pd.Series(0.0001, DAYS)
    base = L.letf(r, 3.0, fr, spread=L.SPREAD, er=L.ER)
    for m in (2, 3):
        stressed = L.letf(r, 3.0, fr, spread=L.SPREAD * m, er=L.ER * m)
        # the extra cost per day: (m - 1) x (2 x spread + er) / 252, both in percent a year
        assert np.allclose(base - stressed, (m - 1) * (2 * L.SPREAD + L.ER) / 100 / 252)


def test_zero_cost_letf_is_the_pure_reset():
    r = noise(4)
    assert np.allclose(L.letf(r, 2.0, pd.Series(0.0003, DAYS), spread=0.0, er=0.0, sw=0.0), 2 * r)


def test_reference_letf_is_the_sites_default():
    from oq_tools.core.tickers import levered
    r, effr = noise(5), pd.Series(0.0002, DAYS)
    for lev in L.LEVERAGES:
        want = levered(r, lev, 1.1, 0.4, effr) - 0.5 * (lev - 1) / 100 / 252
        assert np.allclose(L.reference_letf(r, lev, effr), want)


def test_reference_letf_clips_a_day_below_total_loss():
    got = L.reference_letf(pd.Series([-0.5], DAYS[:1]), 3.0, pd.Series([0.0], DAYS[:1]))
    assert got.iloc[0] == -1.0


def test_vt_proxy_is_the_fixed_mix_of_daily_returns():
    us, ex = noise(6), noise(7)
    assert np.allclose(L.vt_proxy(us, ex, 0.52), 0.52 * us + 0.48 * ex)


def test_fit_us_weight_recovers_a_synthetic_mix():
    us, ex = noise(8, scale=0.012), noise(9, scale=0.010)
    vt = 0.61 * us + 0.39 * ex
    w, te = L.fit_us_weight(us, ex, vt)
    assert w == 0.61 and te == pytest.approx(0.0, abs=1e-12)


def test_fit_us_weight_searches_only_its_grid():
    us, ex = noise(10), noise(11)
    w, _ = L.fit_us_weight(us, ex, 0.9 * us + 0.1 * ex, grid=(0.3, 0.4, 0.5))
    assert w == 0.5


def test_grid_is_the_registered_one():
    assert L.GRID[0] == 0.30 and L.GRID[-1] == 0.80 and len(L.GRID) == 51
    assert L.GRID[22] == 0.52


def test_build_vt_follows_the_proxy_then_the_real_fund():
    us, ex = noise(12), noise(13)
    launch = 400
    real = levels(pd.Series(0.0003, DAYS[launch:]), 50.0)
    px = pd.DataFrame({"VTISIM": levels(us), "VXUSSIM": levels(ex), "VT": real})
    out = L.build_vt(px, 0.5)
    r = out.pct_change().dropna()
    assert out.iloc[0] == 1.0 and out.index[0] == DAYS[0] and out.index[-1] == DAYS[-1]
    proxy = 0.5 * px["VTISIM"].pct_change() + 0.5 * px["VXUSSIM"].pct_change()
    assert np.allclose(r.loc[:DAYS[launch]], proxy.loc[DAYS[1]:DAYS[launch]])     # up to and including the launch day
    assert np.allclose(r.loc[DAYS[launch + 1]:], 0.0003)                            # then the fund itself


def test_build_vt_starts_where_the_shorter_series_starts():
    us, ex = noise(14), noise(15)
    px = pd.DataFrame({"VTISIM": levels(us), "VXUSSIM": levels(ex).where(DAYS >= DAYS[100]),
                       "VT": levels(pd.Series(0.0002, DAYS[500:]), 20.0)})
    assert L.build_vt(px, 0.5).index[0] == DAYS[100]


def test_load_003_exposes_the_stack_rules():
    m = L.load_003()
    for name in ("build_funds", "splice", "target_weights", "period_ends", "next_session", "rolling_cagr",
                 "rolling_summary", "excess_returns"):
        assert callable(getattr(m, name))
    assert m.WEIGHTS["NTSX+GDE"] == {"NTSX": 0.66, "GDE": 0.34}


def test_constants_are_the_registered_ones():
    assert L.LEVERAGES == (1.5, 2.0, 3.0) and L.SPREAD == 0.50 and L.ER == 0.95
    assert L.NAMES == ("SPY", "VT 1x", "VT 1.5x", "VT 2x", "VT 3x", "NTSX+GDE")
