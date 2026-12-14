"""Portfolio stress: closed-form walks, no look-ahead, seeded paths that parallelise, pairing, input guards."""
import numpy as np
import pandas as pd
import pytest

from oq_tools.optimization.allocators import inverse_vol
from oq_tools.portfolio.stress import path_metrics, simulate, stress


def _panel(n: int = 126, k: int = 2, seed: int = 0, start: str = "2020-01-02", rho: float = 0.0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n, k))
    z[:, 1:] = rho * z[:, :1] + np.sqrt(1 - rho**2) * z[:, 1:]
    cols = [chr(ord("A") + i) for i in range(k)]
    return pd.DataFrame(0.0004 + z * np.array([0.01, 0.02, 0.015][:k]), columns=cols,
                        index=pd.bdate_range(start, periods=n))


def test_single_segment_matches_the_closed_form():
    r = _panel(n=15)  # one month: a single rebalance, on the last row
    w = {"A": 0.6, "B": 0.4}
    nav, tgt = simulate(r, w, cost=0.001)
    growth = (1 + r).cumprod().to_numpy()
    held = growth @ np.array([0.6, 0.4])
    assert np.allclose(nav.to_numpy()[:-1], held[:-1])
    drift = np.array([0.6, 0.4]) * growth[-1] / held[-1]
    turnover = np.abs(np.array([0.6, 0.4]) - drift).sum()
    assert nav.iloc[-1] == pytest.approx(held[-1] * (1 - turnover * 0.001))
    assert list(tgt.index) == [r.index[-1]] and tgt.iloc[0].tolist() == [0.6, 0.4]


def test_cost_is_turnover_times_cost_and_zero_cost_is_free():
    r = _panel(n=60)
    w = {"A": 0.5, "B": 0.5}
    free, _ = simulate(r, w, cost=0.0)
    paid, _ = simulate(r, w, cost=0.002)
    assert (paid <= free + 1e-15).all() and paid.iloc[-1] < free.iloc[-1]
    # first month: no rebalance has happened yet, so the two walks are the same
    first_end = r.index.get_indexer([r.index[r.index.month == r.index[0].month][-1]])[0]
    assert np.allclose(free.iloc[:first_end].to_numpy(), paid.iloc[:first_end].to_numpy())


def test_weights_drift_between_rebalances_and_are_restored_at_month_end():
    r = _panel(n=60)
    nav, _ = simulate(r, {"A": 0.5, "B": 0.5}, cost=0.0)
    m = r.index.month
    first = np.flatnonzero(m == m[0])
    held = (1 + r.iloc[first]).cumprod().to_numpy() @ np.array([0.5, 0.5])
    assert np.allclose(nav.iloc[first].to_numpy(), held)
    # the second month starts again from the restored 50/50 of the first month's end value
    second = np.flatnonzero(m == m[first[-1] + 1])
    base = nav.iloc[first[-1]]
    held2 = base * (1 + r.iloc[second]).cumprod().to_numpy() @ np.array([0.5, 0.5])
    assert np.allclose(nav.iloc[second].to_numpy(), held2)


def test_offset_moves_every_rebalance_and_keeps_the_tail():
    r = _panel(n=60)
    _, base = simulate(r, {"A": 0.5, "B": 0.5})
    nav, late = simulate(r, {"A": 0.5, "B": 0.5}, offset=1)
    pos = r.index.get_indexer(base.index)
    assert r.index.get_indexer(late.index).tolist() == [p + 1 for p in pos if p + 1 < len(r)]
    assert nav.notna().all() and len(nav) == len(r)


def test_allocator_does_not_look_ahead():
    r = _panel(n=400, k=3, seed=1)
    _, t1 = simulate(r, inverse_vol, lookback=60)
    changed = r.copy()
    changed.iloc[-1] = 0.5
    _, t2 = simulate(changed, inverse_vol, lookback=60)
    # the last row is the last rebalance day itself: every earlier target is untouched, the last one may move
    assert np.allclose(t1.iloc[:-1].to_numpy(), t2.iloc[:-1].to_numpy())
    assert not np.allclose(t1.iloc[-1].to_numpy(), t2.iloc[-1].to_numpy())


def test_allocator_is_equal_weight_until_it_has_lookback_rows():
    r = _panel(n=70, k=2)
    seen = []

    def spy(window: pd.DataFrame) -> pd.Series:
        seen.append(len(window))
        return pd.Series([0.9, 0.1], index=window.columns)

    _, tgt = simulate(r, spy, lookback=40)
    ends = r.index.get_indexer(r.index.to_series().resample("ME").last())
    assert seen and set(seen) == {40}
    expected_ew = [e + 1 < 40 for e in ends]
    assert [bool(np.allclose(row, [0.5, 0.5])) for row in tgt.to_numpy()] == expected_ew


def test_stress_is_deterministic_and_paths_do_not_depend_on_the_subset():
    r = _panel(n=252)
    t = {"fixed": {"A": 0.5, "B": 0.5}, "inv": inverse_vol}
    full = stress(r, t, n_paths=6, seed=3, lookback=60)
    again = stress(r, t, n_paths=6, seed=3, lookback=60)
    part = stress(r, t, n_paths=6, seed=3, lookback=60, paths=range(2, 5))
    pd.testing.assert_frame_equal(full, again)
    pd.testing.assert_frame_equal(part.reset_index(drop=True), full[full["path"].isin([2, 3, 4])].reset_index(drop=True))
    other = stress(r, t, n_paths=6, seed=4, lookback=60)
    assert not np.allclose(full["cagr"], other["cagr"])


def test_targets_share_the_path_and_allocators_report_mean_weights():
    r = _panel(n=252)
    t = {"x": {"A": 0.5, "B": 0.5}, "y": {"A": 0.5, "B": 0.5}, "inv": inverse_vol}
    out = stress(r, t, n_paths=4, lookback=60)
    x, y = (out[out["config"] == c].reset_index(drop=True) for c in "xy")
    pd.testing.assert_frame_equal(x.drop(columns="config"), y.drop(columns="config"))
    inv = out[out["config"] == "inv"]
    assert inv[["w_A", "w_B"]].notna().all().all() and np.allclose(inv[["w_A", "w_B"]].sum(axis=1), 1)
    assert out.loc[out["config"] == "x", "w_A"].isna().all()


def test_blocks_keep_the_correlation_between_columns():
    r = _panel(n=2520, rho=0.6)
    seen = []

    def grab(window: pd.DataFrame) -> pd.Series:
        seen.append(window.copy())
        return pd.Series([0.5, 0.5], index=window.columns)

    stress(r, {"g": grab}, n_paths=1, lookback=len(r) - 1, block_mean=21, seed=1)
    assert abs(seen[-1].corr().iloc[0, 1] - 0.6) < 0.05


def test_path_metrics_closed_form():
    flat = path_metrics(np.full(252, 1.0))
    assert flat == {"cagr": 0.0, "mdd": 0.0, "sharpe": 0.0}
    up = path_metrics(1.001 ** np.arange(1, 253))
    assert up["cagr"] == pytest.approx(1.001**252 - 1) and up["mdd"] == 0.0 and up["sharpe"] == 0.0
    down = path_metrics(pd.Series([0.9, 0.8, 1.0, 1.0]))
    assert down["mdd"] == pytest.approx(-0.2) and down["cagr"] == pytest.approx(1.0 ** (252 / 4) - 1)
    r = np.array([0.01, -0.01, 0.02, 0.0])
    m = path_metrics(np.cumprod(1 + r))
    assert m["sharpe"] == pytest.approx(r.mean() / r.std(ddof=1) * np.sqrt(252))


@pytest.mark.parametrize("bad, match", [
    ({"A": -0.1, "B": 1.1}, "must be >= 0"),
    ({"A": 0.5, "B": 0.6}, "sum to 1"),
    ({"A": 0.5, "C": 0.5}, "differ from panel columns"),
])
def test_bad_weights_raise(bad, match):
    r = _panel(n=40)
    with pytest.raises(ValueError, match=match):
        simulate(r, bad)
    with pytest.raises(ValueError, match=match):
        stress(r, {"x": bad}, n_paths=1)


def test_bad_panel_and_parameters_raise():
    r = _panel(n=40)
    w = {"A": 0.5, "B": 0.5}
    nan = r.copy()
    nan.iloc[3, 0] = np.nan
    with pytest.raises(ValueError, match="NaN or inf"):
        simulate(nan, w)
    with pytest.raises(ValueError, match="NaN or inf"):
        stress(nan, {"x": w}, n_paths=1)
    with pytest.raises(ValueError, match="cost must be"):
        simulate(r, w, cost=-0.1)
    with pytest.raises(ValueError, match="lookback must be"):
        simulate(r, w, lookback=1)
    with pytest.raises(ValueError, match="offset must be"):
        simulate(r, w, offset=-1)
    with pytest.raises(ValueError, match="offset must be"):
        stress(r, {"x": w}, n_paths=1, offset=-1)
    with pytest.raises(ValueError, match="block_mean must be"):
        stress(r, {"x": w}, n_paths=1, block_mean=0.5)
    with pytest.raises(ValueError, match="no targets"):
        stress(r, {}, n_paths=1)


def test_allocator_needs_fewer_lookback_rows_than_the_panel():
    r = _panel(n=40)
    with pytest.raises(ValueError, match="would never be called"):
        simulate(r, inverse_vol, lookback=40)
    with pytest.raises(ValueError, match="would never be called"):
        stress(r, {"inv": inverse_vol}, n_paths=1, lookback=40)
