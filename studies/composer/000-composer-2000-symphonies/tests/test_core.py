"""The rules of study composer/000 on synthetic data (offline): the windows around the edit, the three execution modes, the
filters of the decay sample, the cuts, the cohorts of the Reality Check and the pre-registered robustness sample. Every
expected number is worked out by hand from the prices built in the test."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

from oq_tools.validation.sharpe import sharpe  # noqa: E402

N = 60
IDX = pd.bdate_range("2024-01-01", periods=N)
EDIT = IDX[30]


def asset(t):
    return {"step": "asset", "ticker": t}


def root(*kids, rebalance="daily"):
    return {"step": "root", "rebalance": rebalance, "children": list(kids)}


def when(ticker, level, kid):
    return {"step": "if-child", "lhs-fn": "current-price", "lhs-val": ticker, "comparator": "gt", "rhs-fixed-value?": True,
            "rhs-val": level, "children": [kid]}


def other(kid):
    return {"step": "if-child", "is-else-condition?": True, "children": [kid]}


def switch_tree():
    """B while A is above 100, C otherwise: A crosses on session 30 (the edit)."""
    return root({"step": "if", "children": [when("A", 100, asset("B")), other(asset("C"))]})


def market():
    a = np.r_[np.full(30, 99.0), np.full(30, 101.0)]
    b_ret = np.where(np.arange(N) % 2 == 1, 0.02, 0.0)  # B: +2% on odd sessions, 0 on even (a Sharpe that is not flat)
    closes = pd.DataFrame({"A": a, "B": 100 * np.cumprod(1 + b_ret), "C": np.full(N, 100.0)}, IDX)
    return closes, closes.shift(1).fillna(closes.iloc[0]), b_ret


def qqq():
    c = pd.Series(100 * np.cumprod(1 + np.where(np.arange(N) % 3 == 0, 0.01, -0.002)), IDX)
    return c, c.shift(1).fillna(c.iloc[0])


def evaluate(**kw):
    closes, opens, _ = market()
    qc, qo = qqq()
    return C.evaluate(switch_tree(), closes, opens, qc, qo, EDIT, common_start=IDX[0], cost=0.0, tax=0.15, **kw)


# ---- the tree ---------------------------------------------------------------------------------------------------------

def test_n_conditions_counts_if_nodes_at_any_depth():
    assert C.n_conditions(root(asset("A"))) == 0
    nested = root({"step": "if", "children": [when("A", 1, {"step": "if", "children": [when("B", 1, asset("C"))]}), other(asset("C"))]})
    assert C.n_conditions(nested) == 2 and C.n_conditions(switch_tree()) == 1


def test_qqq_tree_is_one_asset():
    assert C.qqq_tree()["children"] == [{"step": "asset", "ticker": "QQQ"}]


def test_suspect_flags_a_move_above_100_percent():
    px = pd.DataFrame({"X": [10.0, 10.5, 26.0], "Y": [10.0, 19.9, 21.0]})
    assert C.suspect(px) == frozenset({"X"})


# ---- one symphony over the prices -------------------------------------------------------------------------------------

def test_window_splits_at_the_edit_and_the_session_of_the_edit_is_after():
    row, ret = evaluate()
    assert (row["start"], row["end"], row["edit"]) == (IDX[0].date().isoformat(), IDX[-1].date().isoformat(), EDIT.date().isoformat())
    assert (row["n_before"], row["n_after"]) == (30, 30) and row["n_if"] == 1 and row["suspect"] == 0
    assert row["years"] == pytest.approx((IDX[-1] - IDX[0]).days / 365.25)
    assert ret.index[0] == IDX[0] and ret.dtype == np.float32


def test_close_mode_earns_from_the_session_after_the_signal_and_late_one_session_later():
    row, _ = evaluate()
    _, _, b_ret = market()
    days = (IDX[-1] - IDX[0]).days
    grow = lambda r: (r ** (365.25 / days)) - 1  # noqa: E731
    # decided at the close of session 30 and filled at that close: earns sessions 31..59; late: 32..59
    assert row["close_cagr"] == pytest.approx(grow(np.prod(1 + b_ret[31:])))
    assert row["late_cagr"] == pytest.approx(grow(np.prod(1 + b_ret[32:])))
    assert row["open_cagr"] == pytest.approx(row["close_cagr"])  # the open is the previous close here: no overnight gap
    assert row["close_tpy"] == pytest.approx(2 / row["years"]) == pytest.approx(row["late_tpy"])  # the first purchase and the switch


def test_open_mode_pays_the_overnight_gap():
    closes, _, _ = market()
    gap = closes.shift(1).fillna(closes.iloc[0]) * 1.004  # every open 0.4% above the previous close
    qc, qo = qqq()
    row, _ = C.evaluate(switch_tree(), closes, gap, qc, qo, EDIT, common_start=IDX[0], cost=0.0)
    base, _ = evaluate()
    assert row["open_cagr"] < base["close_cagr"]


def test_sharpe_before_and_after_the_edit():
    row, _ = evaluate()
    _, _, b_ret = market()
    assert row["sh_before"] == 0.0  # C is flat before the edit
    assert row["sh_after"] == pytest.approx(sharpe(pd.Series(np.r_[0.0, b_ret[31:]])))  # session 30 still holds C
    assert row["sh_after_net"] == pytest.approx(row["sh_after"], abs=0.5)  # the tax only takes from a realized gain


def test_qqq_is_measured_on_the_same_windows():
    row, _ = evaluate()
    qc, _ = qqq()
    r = qc.pct_change()
    assert row["q_sharpe"] == pytest.approx(sharpe(r.iloc[1:]))
    assert row["q_sh_before"] == pytest.approx(sharpe(r.iloc[1:30])) and row["q_sh_after"] == pytest.approx(sharpe(r.iloc[30:]))
    _, _, b_ret = market()
    assert row["rel_after"] == pytest.approx(np.prod(1 + b_ret[31:]) / (qc.iloc[-1] / qc.iloc[30]))
    after_tax = 1 + 0.85 * (qc.iloc[-1] / qc.iloc[30] - 1)  # the 15% tax on the gain, everything sold at the last close
    assert row["q_liq_after"] == pytest.approx(after_tax ** (365.25 / (IDX[-1] - IDX[30]).days) - 1)


def test_costs_lower_the_return_and_the_stress_columns_exist():
    closes, opens, _ = market()
    qc, qo = qqq()
    row, _ = C.evaluate(switch_tree(), closes, opens, qc, qo, EDIT, common_start=IDX[0], cost=0.001)
    assert row["open_cagr_c2"] < row["open_cagr"] and row["open_cagr_c3"] < row["open_cagr_c2"]
    assert {"sh_before_c2", "sh_after_c2", "sh_before_c3", "sh_after_c3", "open_sharpe_c3"} <= set(row)


def test_an_edit_before_the_window_leaves_nothing_before():
    closes, opens, _ = market()
    qc, qo = qqq()
    row, _ = C.evaluate(switch_tree(), closes, opens, qc, qo, IDX[0] - pd.Timedelta(days=30), common_start=IDX[0], cost=0.0)
    assert row["n_before"] == 0 and np.isnan(row["sh_before"]) and np.isnan(row["liq_before"]) and row["n_after"] == N
    assert np.isnan(row["q_liq_before"]) and not np.isnan(row["liq_after"])


def test_an_edit_after_the_window_leaves_nothing_after():
    closes, opens, _ = market()
    qc, qo = qqq()
    row, _ = C.evaluate(switch_tree(), closes, opens, qc, qo, IDX[-1] + pd.Timedelta(days=30), common_start=IDX[0], cost=0.0)
    assert row["n_after"] == 0 and np.isnan(row["rel_after"]) and np.isnan(row["sh_after"]) and row["n_before"] == N


def test_the_window_starts_at_the_common_start_when_the_tree_is_ready_earlier():
    closes, opens, _ = market()
    qc, qo = qqq()
    row, _ = C.evaluate(switch_tree(), closes, opens, qc, qo, EDIT, common_start=IDX[10], cost=0.0)
    assert row["start"] == IDX[10].date().isoformat() and row["n_before"] == 20


def test_late_kwargs_moves_a_periodic_schedule_one_session():
    assert C.late_kwargs({"rebalance": "on_change"}, IDX) == {"rebalance": "on_change"}
    kw = C.late_kwargs({"schedule": IDX[[2, 5, N - 1]]}, IDX)
    assert list(kw["schedule"]) == [IDX[3], IDX[6], IDX[N - 1]]  # the last one cannot move past the end


def test_a_periodic_symphony_late_still_trades():
    closes, opens, _ = market()
    qc, qo = qqq()
    tree = root({"step": "if", "children": [when("A", 100, asset("B")), other(asset("C"))]}, rebalance="weekly")
    row, _ = C.evaluate(tree, closes, opens, qc, qo, EDIT, common_start=IDX[0], cost=0.0)
    assert row["late_cagr"] != row["close_cagr"] and row["late_tpy"] > 0


# ---- reproduction -----------------------------------------------------------------------------------------------------

def official(W):
    ow = W.copy()
    ow["$USD"] = 0.0  # the placeholder columns of the official weights
    return ow


def test_reproduction_is_total_for_equal_weights_and_drops_with_each_different_day():
    closes, opens, _ = market()
    prep = C._prepare(switch_tree(), closes)
    W = prep[1]
    eq = C._run(prep, closes, opens, start=W.index[0], execution="close", cost=0.0).gross.equity
    same = C.reproduction(switch_tree(), closes, opens, official(W), eq)
    assert same["sessions"] == N and same["equal"] == 1.0 and same["gap"] == pytest.approx(0.0, abs=1e-9)
    bad = official(W)
    bad.iloc[:6, bad.columns.get_loc("C")], bad.iloc[:6, bad.columns.get_loc("B")] = 0.0, 1.0  # 6 days at the wrong asset
    off = C.reproduction(switch_tree(), closes, opens, bad, eq)
    assert off["equal"] == pytest.approx(1 - 6 / N)
    half = official(W) * 0.97  # an L1 distance of 0.03 is still equal; 0.06 is not
    assert C.reproduction(switch_tree(), closes, opens, half, eq)["equal"] == 1.0
    assert C.reproduction(switch_tree(), closes, opens, official(W) * 0.94, eq)["equal"] == 0.0


def test_reproduction_reads_the_gap_against_the_official_curve():
    closes, opens, _ = market()
    prep = C._prepare(switch_tree(), closes)
    W = prep[1]
    eq = C._run(prep, closes, opens, start=W.index[0], execution="close", cost=0.0).gross.equity
    slower = eq.iloc[0] * (eq / eq.iloc[0]) ** 0.5  # an official curve that grew half as fast, in log terms
    r = C.reproduction(switch_tree(), closes, opens, official(W), slower)
    assert r["gap"] > 0 and r["cagr"] == pytest.approx(C._cagr(eq))


def test_reproduction_normalises_the_official_symbols():
    closes, opens, _ = market()
    prep = C._prepare(switch_tree(), closes)
    W = prep[1]
    eq = C._run(prep, closes, opens, start=W.index[0], execution="close", cost=0.0).gross.equity
    ow = official(W).rename(columns={"B": "EQUITIES::B//USD"})
    assert C.reproduction(switch_tree(), closes, opens, ow, eq)["equal"] == 1.0


# ---- the sample ---------------------------------------------------------------------------------------------------------

def rows(**over):
    base = {"symphony_id": "a", "status": "ok", "years": 8.0, "n_if": 3, "open_vol": 0.2, "suspect": 0, "n_after": 400,
            "open_cagr": 0.1, "open_sharpe": 1.0, "open_tpy": 5.0}
    out = [{**base, "symphony_id": f"id{i}", "open_cagr": 0.1 + i / 100} for i in range(7)]
    for i, (k, v) in enumerate([("status", "timeout"), ("years", 4.9), ("n_if", 0), ("open_vol", 0.079), ("suspect", 1), ("n_after", 251)]):
        out[i + 1][k] = v
    return pd.DataFrame(out)


def test_each_filter_removes_its_own_row_and_the_rest_stay():
    df = rows()
    assert list(C.decay_sample(df)) == [True] + [False] * 6
    assert C.decay_sample(df.assign(years=5.0, n_after=252, open_vol=0.08)).sum() >= 4  # the bars are inclusive


def test_a_duplicate_keeps_the_lowest_id_and_a_failing_twin_does_not_count():
    df = pd.concat([rows().iloc[[0]], rows().iloc[[0]].assign(symphony_id="id0b"), rows().iloc[[0]].assign(symphony_id="id0a", n_after=10)])
    assert dict(zip(df.symphony_id, C.decay_sample(df))) == {"id0": True, "id0b": False, "id0a": False}
    nine = rows().iloc[[0]].assign(symphony_id="id0", open_cagr=0.1 + 2e-10)  # within 1e-9: the same symphony
    both = pd.concat([rows().iloc[[0]].assign(symphony_id="z"), nine])
    assert list(C.decay_sample(both)) == [False, True]


def test_paired_needs_250_sessions_before_the_edit():
    assert list(C.paired(pd.DataFrame({"n_before": [249, 250, 0]}))) == [False, True, False]


def frame(n=100):
    rng = np.random.default_rng(0)
    sh = np.arange(n) / 10
    return pd.DataFrame({"symphony_id": [f"s{i:03d}" for i in range(n)], "sh_before": sh, "sh_after": 1.0 - sh / 10 + rng.normal(0, 0.01, n),
                         "q_sh_after": 0.5, "n_if": np.arange(n), "node_count": np.arange(n) * 10})


def test_deciles_are_equal_in_size_ordered_and_read_the_share_that_beats_qqq():
    t = C.deciles(frame())
    assert list(t.index) == [f"D{i}" for i in range(1, 11)] and set(t["n"]) == {10}
    assert t["sh_before"].is_monotonic_increasing and t["sh_after"].is_monotonic_decreasing
    assert t.loc["D1", "beats_after"] == 1.0 and t.loc["D10", "beats_after"] == 0.0  # after = 1 - sh/10: QQQ's 0.5 is crossed at sh = 5


def test_complexity_buckets_have_inclusive_edges():
    df = pd.DataFrame({"n_if": [5, 6, 20, 21, 60, 61, 200, 201], "sh_before": 1.0, "sh_after": [1.0] * 4 + [0.0] * 4, "q_sh_after": 0.5})
    t = C.complexity_buckets(df)
    assert list(t["n"]) == [1, 2, 2, 2, 1] and list(t.index) == ["<=5", "6-20", "21-60", "61-200", ">200"]
    assert list(t["beats_after"][:2]) == [1.0, 1.0] and t.loc["61-200", "beats_after"] == 0.0 and t.loc["21-60", "beats_after"] == 0.5
    assert np.isnan(C.complexity_buckets(df.iloc[:1]).loc[">200", "beats_after"])


def test_spearman_ci_is_exact_on_a_monotone_pair_and_repeatable():
    x = np.arange(50.0)
    assert C.spearman_ci(x, -x, 200, 0) == pytest.approx((-1.0, -1.0, -1.0))
    y = x + np.random.default_rng(1).normal(0, 20, 50)
    a, b = C.spearman_ci(x, y, 200, 7), C.spearman_ci(x, y, 200, 7)
    assert a == b and a[1] < a[0] < a[2]
    assert C.spearman([1, 2, 3], [1, 2, 3]) == pytest.approx(1.0)


def test_partial_spearman_removes_the_shared_term():
    rng = np.random.default_rng(3)
    z, a = rng.normal(size=400), rng.normal(0, 0.3, 400)
    x, y = z + rng.normal(0, 0.3, 400), -z + rng.normal(0, 0.3, 400)
    assert C.spearman(x, y) < -0.8 and abs(C.partial_spearman(x, y, z)) < 0.2  # all of their correlation is z
    assert C.partial_spearman(z + a, z + a + rng.normal(0, 0.1, 400), z) > 0.8  # they share `a` besides z


# ---- the Reality Check --------------------------------------------------------------------------------------------------

def returns(n=300, k=6, seed=0):
    rng = np.random.default_rng(seed)
    d = pd.bdate_range("2012-01-04", periods=n)
    R = pd.DataFrame(rng.normal(0.0005, 0.012, (n, k)), d, columns=[f"c{i}" for i in range(k)])
    q = pd.Series(rng.normal(0.0004, 0.01, n), d)
    return R, q


def test_rc_matrix_drops_gaps_flat_columns_and_duplicates():
    R, q = returns()
    R["dup"] = R["c0"]
    R["flat"] = 0.0001 * rng_noise(len(R))  # annual volatility far below 8%
    R["gap"] = R["c1"].where(np.arange(len(R)) != 5)
    D, ids = C.rc_matrix(R, q)
    assert ids == ["c0", "c1", "c2", "c3", "c4", "c5"] and D.shape == (len(R), 6)
    expected = (R["c2"] / R["c2"].std() - q / q.std()).to_numpy()
    assert D[:, 2] == pytest.approx(expected)


def rng_noise(n):
    return np.random.default_rng(5).normal(0, 1, n)


def test_cohorts_select_by_start_and_edit_and_judge_from_their_date():
    R, q = returns()
    starts = pd.Series(pd.to_datetime(["2012-01-04", "2012-01-04", "2012-01-12", "2012-06-01", "2012-01-04", "2012-01-04"]), index=R.columns)
    edits = pd.Series(pd.to_datetime(["2012-08-01", "2013-08-01", "2012-09-01", "2012-09-01", "2012-02-01", "2013-09-01"]), index=R.columns)
    kw = {"resamples": 50, "block_mean": 20, "seed": 0}
    ins = C.cohort_rc(R, q, starts, edits, {"starts_by": "2012-01-13", "from": "2012-01-03"}, **kw)
    assert ins["n_ids"] == 5 and ins["N"] == 5 and ins["T"] == len(R) and 0 <= ins["spa_p"] <= 1 and ins["best"] in R.columns
    oos = C.cohort_rc(R, q, starts, edits, {"edited_by": "2012-12-31", "from": "2012-07-02"}, **kw)
    assert oos["n_ids"] == 4 and oos["T"] == (R.index >= "2012-07-02").sum()  # c0, c2, c3, c4 (edited and started by the date)
    empty = C.cohort_rc(R, q, starts, edits, {"edited_by": "2011-12-31", "from": "2012-07-02"}, **kw)
    assert empty["N"] == 0 and np.isnan(empty["rc_p"]) and empty["best"] is None


# ---- the robustness sample ----------------------------------------------------------------------------------------------

def test_robust_sample_is_deterministic_per_decile_and_respects_the_node_cap():
    df = frame()
    a = C.robust_sample(df, per_decile=2, max_nodes=700, seed=0)
    assert a == C.robust_sample(df, per_decile=2, max_nodes=700, seed=0) and a != C.robust_sample(df, per_decile=2, max_nodes=700, seed=1)
    pool = df.set_index("symphony_id")
    assert len(a) == len(set(a)) and (pool.loc[a, "node_count"] <= 700).all()
    deciles = pd.qcut(df["sh_before"].rank(method="first"), 10, labels=False).set_axis(df["symphony_id"])
    assert deciles.loc[a].value_counts().max() == 2 and deciles.loc[a].nunique() == 8  # deciles 8 and 9 have no symphony under the cap
