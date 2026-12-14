"""Tests of study portfolio/006's own rules (src/shootout.py) on synthetic data: offline, no database."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import shootout as S  # noqa: E402

TH = {"mdd_floor": -0.55, "p_min": 0.95, "gap_min": 0.0}


def test_prefixed():
    assert list(S.prefixed(pd.DataFrame({"TQQQ": [1.0], "CASH": [0.0]}), "T").columns) == ["T:TQQQ", "T:CASH"]


def test_held_shifts_by_delay_and_starts_in_off():
    idx = pd.bdate_range("2020-01-01", periods=5)
    dec = pd.DataFrame({"A": [1, 0, 1, 1, 0], "B": [0, 1, 0, 0, 1]}, idx, dtype=float)
    w = S.held(dec, idx, delay=1, off="B")
    assert w["A"].tolist() == [0, 1, 0, 1, 1]
    assert w["B"].tolist() == [1, 0, 1, 0, 0]


def test_held_reads_the_last_decision_on_another_calendar():
    dec = pd.DataFrame({"A": [1.0, 0.0], "C": [0.0, 1.0]}, pd.to_datetime(["2020-01-01", "2020-01-03"]))
    sess = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06"])
    w = S.held(dec, sess, delay=0, off="C")
    assert w["A"].tolist() == [1.0, 0.0, 0.0]          # 01-02 reads 01-01's decision, never 01-03's (no look-ahead)


def test_held_before_first_decision_is_off_and_rows_must_sum_to_one():
    dec = pd.DataFrame({"A": [1.0]}, pd.to_datetime(["2020-01-03"]))
    w = S.held(dec, pd.to_datetime(["2020-01-02", "2020-01-03"]), delay=0, off="CASH")
    assert w.loc["2020-01-02", "CASH"] == 1.0 and w.loc["2020-01-03", "A"] == 1.0
    with pytest.raises(ValueError, match="add up to 1"):
        S.held(pd.DataFrame({"A": [0.5]}, pd.to_datetime(["2020-01-03"])), pd.to_datetime(["2020-01-03"]), delay=0, off="CASH")


def _row(**kw):
    base = {"mdd_long": -0.45, "mdd_real": -0.35, "p_long": 0.97, "gap_real": 0.01, "gap_cost3": 0.01, "gap_d2": 0.01, "cagr_long": 0.20}
    return base | kw


@pytest.mark.parametrize("kw,clause", [({"mdd_long": -0.56}, "a_drawdown"), ({"mdd_real": -0.60}, "a_drawdown"), ({"p_long": 0.94}, "b_p"),
                                       ({"gap_real": -0.001}, "c_gap"), ({"gap_cost3": 0.0}, "c_gap"), ({"gap_d2": None}, "c_gap")])
def test_admissible_each_clause(kw, clause):
    assert S.admissible(_row(), TH)["admissible"]
    got = S.admissible(_row(**kw), TH)
    assert not got[clause] and not got["admissible"]


def test_decide_picks_highest_cagr_among_admissible():
    rows = {"M4UX|0.2": _row(), "M4UX|0.3": _row(), "X|0.2": _row(cagr_long=0.21), "X|0.3": _row(cagr_long=0.25, mdd_long=-0.58), "Y|0.3": _row(cagr_long=0.23)}
    d = S.decide(rows, TH, "M4UX", (0.2, 0.3))
    assert (d["winner"], d["weight"], d["kept_reference"]) == ("Y", 0.3, False)
    assert d["admissible"] == ["X|0.2", "Y|0.3"]


def test_decide_keeps_reference_at_largest_weight_clearing_drawdown():
    rows = {"M4UX|0.2": _row(), "M4UX|0.3": _row(mdd_long=-0.60), "X|0.3": _row(p_long=0.5)}
    assert S.decide(rows, TH, "M4UX", (0.2, 0.3))["weight"] == 0.2
    rows["M4UX|0.3"] = _row()
    assert S.decide(rows, TH, "M4UX", (0.2, 0.3))["weight"] == 0.3


def test_path_irr_no_contribution_is_cagr():
    L = 252 * 20
    final = np.array([10_000 * 1.1 ** 20, 10_000 * 0.95 ** 20])
    np.testing.assert_allclose(S.path_irr(final, initial=10_000, contrib=0, every=21, L=L), [0.10, -0.05], atol=1e-9)


def test_path_irr_with_contributions_matches_future_value():
    L, every, r = 252 * 5, 21, 0.08
    tc = (L - (S.contrib_days(L, every) + 1)) / 252
    final = 10_000 * (1 + r) ** 5 + (1_000 * (1 + r) ** tc).sum()
    np.testing.assert_allclose(S.path_irr(np.array([final]), initial=10_000, contrib=1_000, every=every, L=L), [r], atol=1e-9)


def test_mc_read_pairs_paths():
    ref = pd.DataFrame({"path": [0, 1, 2, 3], "final": [10, 10, 10, 10.0], "max_dd": -0.3, "beats_core": True})
    cand = pd.DataFrame({"path": [0, 1, 2, 3], "final": [11, 9, 12, 13.0], "max_dd": [-0.2, -0.6, -0.5, -0.4], "beats_core": [True, False, True, True]})
    m = S.mc_read(cand, ref, floor=-0.55, initial=10, contrib=0, every=21, L=252)
    assert m["p_beats_ref"] == 0.75 and m["p_mdd_ok"] == 0.75 and m["p_beats_core"] == 0.75
    with pytest.raises(ValueError, match="not aligned"):
        S.mc_read(cand.iloc[::-1], ref, floor=-0.55, initial=10, contrib=0, every=21, L=252)


def test_crash_return():
    u = pd.Series([1.0, 2.0, 1.0, 1.5], pd.bdate_range("2020-01-01", periods=4))
    assert S.crash_return(u, "2020-01-02", "2020-01-03") == -0.5
    assert S.crash_return(u, "2019-01-01", "2020-01-03") is None
