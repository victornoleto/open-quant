"""Sensitivity of a signal to the length of the history it is computed on."""

import numpy as np
import pandas as pd
import pytest

from oq_tools.signals.trend import ema, ma_signal, sma
from oq_tools.validation.history import history_sensitivity


def walk(n: int = 600, seed: int = 0) -> pd.Series:
    r = np.random.default_rng(seed).normal(0.0003, 0.012, n)
    return pd.Series(100 * np.cumprod(1 + r), pd.bdate_range("2000-01-03", periods=n))


def test_a_finite_window_needs_only_its_window():
    out = history_sensitivity(walk(), lambda p: sma(p, 50), [49, 50, 200], checks=40)
    assert out.index.tolist() == [49, 50, 200] and out.index.name == "sessions"
    assert out["changed"].tolist() == [40, 0, 0]  # one session short, the average is missing: that is a change
    assert out["checks"].eq(40).all()


def test_a_recursive_average_converges_as_the_history_grows():
    out = history_sensitivity(walk(), lambda p: ema(p, 50), [60, 150, 400], checks=40, tol=1e-12)
    assert out["changed"].eq(40).all()
    assert out["max_diff"].is_monotonic_decreasing and out["max_diff"].iloc[-1] < 1e-3 * out["max_diff"].iloc[0]


def test_a_held_state_is_lost_when_the_entry_is_out_of_the_history():
    # crosses the upper edge at session 20 and then stays inside the band: only a history with the crossing knows it is on
    px = pd.Series([100.0] * 20 + [110.0] + [100.0] * 29, pd.bdate_range("2000-01-03", periods=50))
    out = history_sensitivity(px, lambda p: ma_signal(p, 5, enter=0.05, exit=0.05), [10, 40], checks=1)
    assert out["changed"].tolist() == [1, 0]
    assert out["max_diff"].tolist() == [1.0, 0.0]
    assert out.loc[10, "last_changed"] == px.index[-1] and pd.isna(out.loc[40, "last_changed"])


def test_the_checks_are_the_last_sessions_and_last_changed_is_the_latest_of_them():
    px = walk(100)
    special = px.index[95]

    def signal(p):  # differs from the full run on one session only
        return pd.Series(np.where((p.index == special) & (len(p) < 96), 1.0, 0.0), p.index)

    assert history_sensitivity(px, signal, [20], checks=5).loc[20, ["changed", "last_changed"]].tolist() == [1, special]
    assert history_sensitivity(px, signal, [20], checks=4).loc[20, "changed"] == 0


def test_a_frame_of_weights_counts_a_session_once():
    px = pd.DataFrame({"A": walk(seed=1), "B": walk(seed=2)})
    out = history_sensitivity(px, lambda p: p.ewm(span=20, adjust=False).mean(), [30], checks=10)
    assert out.loc[30, "changed"] == 10


def test_bad_inputs_say_what_to_pass():
    px = walk(100)
    with pytest.raises(ValueError, match="at least 1"):
        history_sensitivity(px, lambda p: p, [0])
    with pytest.raises(ValueError, match="at least 1"):
        history_sensitivity(px, lambda p: p, [10], checks=0)
    with pytest.raises(ValueError, match="has 100 sessions.*needs 101"):
        history_sensitivity(px, lambda p: p, [50], checks=52)
    with pytest.raises(ValueError, match="index of the data"):
        history_sensitivity(px, lambda p: p.iloc[1:], [50], checks=10)
