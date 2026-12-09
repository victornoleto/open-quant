"""Symphony robustness: window and threshold perturbation, branch ablation and synthetic markets that re-run the rule.
Every case is a minimal tree on hand-built prices, with an answer worked out by hand (offline, no market database)."""

import copy

import numpy as np
import pandas as pd
import pytest

from oq_tools.tactical import symphony_robust as rob
from oq_tools.tactical.symphony import Symphony
from oq_tools.validation.bootstrap import stationary_indices


def px(start="2024-01-01", **cols):
    n = len(next(iter(cols.values())))
    return pd.DataFrame(cols, index=pd.bdate_range(start, periods=n), dtype=float)


def asset(t):
    return {"step": "asset", "ticker": t}


def root(*kids, rebalance="daily", **kw):
    return {"step": "root", "rebalance": rebalance, **kw, "children": list(kids)}


def if_(*branches):
    return {"step": "if", "children": list(branches)}


def when(lhs_fn, lhs, comparator, rhs, kid, lhs_window=None, rhs_fn=None, rhs_window=None):
    """An if-child: `rhs` is a fixed value unless `rhs_fn` is given."""
    c = {"step": "if-child", "lhs-fn": lhs_fn, "lhs-val": lhs, "comparator": comparator, "children": [kid]}
    if lhs_window is not None:
        c["lhs-window-days"] = lhs_window
    if rhs_fn is None:
        c.update({"rhs-fixed-value?": True, "rhs-val": rhs})
    else:
        c.update({"rhs-fn": rhs_fn, "rhs-val": rhs, "rhs-window-days": rhs_window})
    return c


def other(kid):
    return {"step": "if-child", "is-else-condition?": True, "children": [kid]}


def total_return(res):
    eq = res.gross.equity
    return float(eq.iloc[-1] / eq.iloc[0] - 1)


def label(variants, text):
    """The one variant whose label contains `text`."""
    hit = [t for name, t in variants if text in name]
    assert len(hit) == 1, [n for n, _ in variants]
    return hit[0]


def random_prices(n=60, seed=1, **extra):
    rng = np.random.default_rng(seed)
    cols = {t: 100 * np.cumprod(1 + rng.normal(0.0005, 0.01, n)) for t in "ABC"}
    return px(**cols, **extra)


# ---------------------------------------------------------------- a window that moves the signal on the right day

def daily_signal_prices():
    """A is 100 except 101 on session 17 and 99 on session 19, 30 sessions. cumulative-return(A, 10) > 0 compares with
    A[t-10] and the 12-session one with A[t-12]: from session 12 on they differ only on session 29 (100 > 99, but
    100 < 101)."""
    a = np.full(30, 100.0)
    a[17], a[19] = 101.0, 99.0
    return px(A=a, B=100.0 + np.arange(30), C=100.0 + np.arange(30))


def window_tree(window_format):
    cond = when("cumulative-return", "A", "gt", 0, asset("B"), lhs_window=10)
    if window_format == "params":
        del cond["lhs-window-days"]
        cond["lhs-fn-params"] = {"window": 10}
    return root(if_(cond, other(asset("C"))))


@pytest.mark.parametrize("window_format", ["days", "params"])
def test_a_perturbed_window_changes_the_signal_on_the_right_day(window_format):
    tree, prices = window_tree(window_format), daily_signal_prices()
    key = "lhs-window-days" if window_format == "days" else "lhs-fn-params.window"
    assert [(p["path"], p["key"], p["value"]) for p in rob.parameters(tree)] == [((0, 0), key, 10.0),
                                                                                  ((0, 0), "rhs-val", 0.0)]
    variant = label(rob.variants(tree, mode="grid"), "0/0 " + key + " 10->12")
    base, moved = (Symphony(t).weights(prices)["B"].iloc[12:] for t in (tree, variant))
    assert (base != moved).tolist() == [False] * 17 + [True]
    assert base.index[-1] == prices.index[29] and base.iloc[-1] == 1.0 and moved.iloc[-1] == 0.0


def test_the_original_tree_is_never_touched():
    tree, prices = window_tree("days"), daily_signal_prices()
    before = copy.deepcopy(tree)
    rob.variants(tree, mode="grid")
    rob.variants(tree, n=3)
    rob.ablations(tree)
    rob.perturbation_test(tree, prices, n=3)
    rob.ablation_test(tree, prices)
    rob.synthetic_test({"s": tree}, prices, paths=2, block=10)
    assert tree == before


# ---------------------------------------------------------------- parameters and variants

def kitchen_sink():
    rsi = when("relative-strength-index", "A", "lt", 70, asset("A"), lhs_window=14)
    drop = when("current-price", "A", "lt", 3, asset("B"))              # a fixed number, but no window
    one = when("moving-average-price", "A", "gt", "B", asset("C"), lhs_window=1, rhs_fn="moving-average-price",
               rhs_window=50)                                           # window 1 stays out; rhs window 50 goes in
    fixed = when("cumulative-return", "A", "gt", 50, asset("C"), lhs_window="20")  # a window written as text
    fixed["rhs-val"] = "50"
    filt = {"step": "filter", "sort-by-fn": "moving-average-return", "sort-by-fn-params": {"window": 30},
            "select-fn": "top", "select-n": 1, "children": [asset("A"), asset("B")]}
    filt_days = {"step": "filter", "sort-by-fn": "cumulative-return", "sort-by-window-days": 40,
                 "select-fn": "top", "select-n": 1, "children": [asset("A"), asset("B")]}
    filt_price = {"step": "filter", "sort-by-fn": "current-price", "sort-by-window-days": 40,
                  "select-fn": "top", "select-n": 1, "children": [asset("A"), asset("B")]}
    text = when("cumulative-return", "A", "gt", "abc", asset("B"), lhs_window=1)  # rejected by the interpreter
    inv = {"step": "wt-inverse-vol", "window-days": 25, "children": [asset("A"), asset("B")]}
    inv_default = {"step": "wt-inverse-vol", "children": [asset("A"), asset("B")]}
    return root(if_(rsi, drop, one, fixed, text, other(asset("C"))), filt, filt_days, filt_price, inv, inv_default)


def test_parameters_in_pre_order_without_the_ones_that_do_not_matter():
    got = [(p["path"], p["key"], p["kind"], p["value"], p["rsi"]) for p in rob.parameters(kitchen_sink())]
    assert got == [
        ((0, 0), "lhs-window-days", "window", 14.0, False),
        ((0, 0), "rhs-val", "threshold", 70.0, True),
        ((0, 1), "rhs-val", "threshold", 3.0, False),
        ((0, 2), "rhs-window-days", "window", 50.0, False),
        ((0, 3), "lhs-window-days", "window", 20.0, False),
        ((0, 3), "rhs-val", "threshold", 50.0, False),
        ((1,), "sort-by-fn-params.window", "window", 30.0, False),
        ((2,), "sort-by-window-days", "window", 40.0, False),
        ((4,), "window-days", "window", 25.0, False)]


def test_an_empty_or_missing_window_is_not_a_parameter():
    empty = when("cumulative-return", "A", "gt", 0, asset("B"))
    empty["lhs-window-days"], empty["lhs-fn-params"] = "", {"window": ""}
    short = {"step": "filter", "sort-by-fn": "cumulative-return", "sort-by-window-days": 1, "select-fn": "top",
             "select-n": 1, "children": [asset("A"), asset("B")]}
    assert [p["key"] for p in rob.parameters(root(if_(empty, other(asset("C"))), short))] == ["rhs-val"]


def test_a_tree_with_nothing_to_perturb_or_ablate_raises():
    for call in (lambda: rob.variants(root(asset("A"))), lambda: rob.ablations(root(asset("A")))):
        with pytest.raises(ValueError, match="no .* to"):
            call()


def test_grid_variants_move_one_value_at_a_time():
    tree = root(if_(when("relative-strength-index", "A", "lt", 70, asset("A"), lhs_window=10),
                    when("cumulative-return", "A", "gt", 50, asset("B"), lhs_window=2), other(asset("C"))))
    got = rob.variants(tree, mode="grid")
    assert len(got) == 2 * 4  # (window, threshold) of the RSI branch and of the other
    assert [(p["key"], p["value"]) for p in rob.parameters(label(got, "10->8"))] == [
        ("lhs-window-days", 8.0), ("rhs-val", 70.0), ("lhs-window-days", 2.0), ("rhs-val", 50.0)]
    for text, branch, key, want in [("10->12", 0, "lhs-window-days", 12), ("70->65", 0, "rhs-val", 65),
                                    ("70->75", 0, "rhs-val", 75), ("50->37.5", 1, "rhs-val", 37.5),
                                    ("50->62.5", 1, "rhs-val", 62.5)]:
        assert label(got, text)["children"][0]["children"][branch][key] == want
    # a window of 2 cannot go below 2
    assert [n for n, _ in got if n.startswith("0/1 lhs-window-days")] == ["0/1 lhs-window-days 2->2"] * 2
    # RSI threshold without points: a plain percentage
    plain = rob.variants(tree, mode="grid", rsi_points=None)
    assert {t["children"][0]["children"][0]["rhs-val"] for n, t in plain if "0/0 rhs-val" in n} == {52.5, 87.5}
    # each one differs from the original in exactly one value
    base = [p["value"] for p in rob.parameters(tree)]
    for _, v in got:
        assert sum(a != b for a, b in zip(base, (p["value"] for p in rob.parameters(v)))) <= 1


def test_sample_variants_are_seeded_and_stay_in_range():
    tree = root(if_(when("relative-strength-index", "A", "lt", 70, asset("A"), lhs_window=20),
                    when("cumulative-return", "A", "gt", 50, asset("B"), lhs_window=20), other(asset("C"))))
    a, b, c = (rob.variants(tree, n=30, seed=s) for s in (7, 7, 8))
    assert len(a) == 30 and [n for n, _ in a][:2] == ["sample 0", "sample 1"]
    assert a == b and a != c
    for _, v in a:
        w1, t1, w2, t2 = (p["value"] for p in rob.parameters(v))
        assert 16 <= w1 <= 24 and 16 <= w2 <= 24
        assert 65 <= t1 <= 75              # 70 ± 5 RSI points
        assert 37.5 <= t2 <= 62.5          # 50 ± 25%
    assert len({p["value"] for _, v in a for p in rob.parameters(v)}) > 20  # the values really vary


def test_perturb_sets_the_named_value_on_a_copy():
    tree = window_tree("params")
    before = copy.deepcopy(tree)
    got = rob.perturb(tree, {((0, 0), "lhs-fn-params.window"): 12, ((0, 0), "rhs-val"): 5.0})
    assert got["children"][0]["children"][0]["lhs-fn-params"] == {"window": 12}
    assert got["children"][0]["children"][0]["rhs-val"] == 5.0 and tree == before
    with pytest.raises(ValueError, match="no node at path"):
        rob.perturb(tree, {((9,), "rhs-val"): 1})


def test_perturbation_runs_every_variant_over_the_same_sessions():
    tree, prices = window_tree("days"), daily_signal_prices()
    got = rob.perturbation_test(tree, prices, metric=lambda res: len(res.gross.equity), mode="grid")
    assert got.index[0] == "original" and len(got) == 1 + 4
    assert got["metric"].tolist() == [18.0] * 5  # sessions 12..29: the window 12 sets the start, for everyone
    assert got["delta"].tolist() == [0.0] * 5
    moved = rob.perturbation_test(tree, prices, mode="grid", start=prices.index[14])
    assert len(moved) == 5 and moved.loc["original", "delta"] == 0.0


def test_perturbation_test_defaults_to_the_sharpe_of_the_gross_curve():
    tree, prices = window_tree("days"), random_prices()
    got = rob.perturbation_test(tree, prices, n=5, seed=3)
    assert got.index.tolist() == ["original"] + [f"sample {i}" for i in range(5)]
    common = max(rob.first_ready(t, prices) for _, t in [("original", tree), *rob.variants(tree, n=5, seed=3)])
    want = rob.sharpe_metric(rob.simulate_tree(tree, prices, start=common))  # the same rule, a common start
    assert got.loc["original", "metric"] == pytest.approx(want, abs=1e-12)
    assert got["delta"].tolist() == pytest.approx((got["metric"] - got.loc["original", "metric"]).tolist())


# ---------------------------------------------------------------- ablation

def test_ablating_a_branch_that_is_never_chosen_changes_nothing():
    tree = root(if_(when("cumulative-return", "A", "gt", 1e9, asset("B"), lhs_window=30), other(asset("C"))))
    prices = random_prices()
    assert [n for n, _ in rob.ablations(tree)] == ["0[0] -> else"]
    for metric in (rob.sharpe_metric, lambda res: float(res.gross.equity.iloc[-1])):
        got = rob.ablation_test(tree, prices, metric=metric)
        assert got.index.tolist() == ["original", "0[0] -> else"]
        assert got["delta"].tolist() == [0.0, 0.0]  # exactly: the variant starts where the original does


def test_ablating_a_branch_that_is_always_chosen_drops_the_metric():
    n = 5
    prices = px(A=100 * 1.01 ** np.arange(n), C=100.0, D=100 * 1.02 ** np.arange(n))
    tree = root(if_(when("current-price", "A", "gt", 0, asset("A")), other(asset("D"))))
    up, rich = 1.01 ** 4 - 1, 1.02 ** 4 - 1
    got = rob.ablation_test(tree, prices, metric=total_return)
    assert got["metric"].tolist() == pytest.approx([up, rich]) and got.index.tolist() == ["original", "0[0] -> else"]
    assert got["delta"].tolist() == pytest.approx([0.0, rich - up])
    flat = rob.ablation_test(tree, prices, replace="cash", metric=total_return)  # weight 0: parked cash
    assert flat.index.tolist() == ["original", "0[0] -> cash"]
    assert flat["metric"].tolist() == pytest.approx([up, 0.0])
    parked = rob.ablation_test(tree, prices, replace="cash", cash="C", metric=total_return)
    assert parked["metric"].tolist() == pytest.approx([up, 0.0]) and parked.index[1] == "0[0] -> cash"
    held = rob.ablate(tree, (0,), 0, replace="cash", cash="D")
    assert held["children"][0]["children"][0]["children"] == [asset("D")] and tree["children"][0]["children"][0][
        "children"] == [asset("A")]


def test_removing_a_condition_hands_its_days_to_the_next_one():
    x = px(X=[1, 4, 6, 2, 7], A=1.0, B=1.0, C=1.0)
    tree = root(if_(when("current-price", "X", "gt", 5, asset("A")), when("current-price", "X", "gt", 3, asset("B")),
                    other(asset("C"))))
    assert [n for n, _ in rob.ablations(tree)] == ["0[0] -> else", "0[1] -> else"]
    w = lambda t, c: Symphony(t).weights(x).reindex(columns=["A", "B", "C"], fill_value=0.0)[c].tolist()  # noqa: E731
    assert w(tree, "A") == [0, 0, 1, 0, 1] and w(tree, "B") == [0, 1, 0, 0, 0] and w(tree, "C") == [1, 0, 0, 1, 0]
    first = rob.ablate(tree, (0,), 0)
    assert w(first, "A") == [0] * 5 and w(first, "B") == [0, 1, 1, 0, 1] and w(first, "C") == [1, 0, 0, 1, 0]
    second = rob.ablate(tree, (0,), 1)
    assert w(second, "B") == [0] * 5 and w(second, "A") == [0, 0, 1, 0, 1] and w(second, "C") == [1, 1, 0, 1, 0]


def test_ablate_checks_where_it_cuts():
    tree = root(if_(when("current-price", "A", "gt", 0, asset("A")), other(asset("C"))))
    with pytest.raises(ValueError, match="is not an if"):
        rob.ablate(tree, (), 0)
    with pytest.raises(ValueError, match="no node at path"):
        rob.ablate(tree, (4,), 0)
    with pytest.raises(ValueError, match="else"):
        rob.ablate(tree, (0,), 1)
    with pytest.raises(ValueError, match="no branch 5"):
        rob.ablate(tree, (0,), 5)
    with pytest.raises(ValueError, match="replace must be"):
        rob.ablate(tree, (0,), 0, replace="drop")


# ---------------------------------------------------------------- block indices and synthetic prices

def test_block_indices():
    rng = np.random.default_rng(0)
    assert rob.block_indices(5, 5, 5, rng).tolist() == [0, 1, 2, 3, 4]  # one block = the whole series
    assert rob.block_indices(5, 12, 5, rng).tolist() == [0, 1, 2, 3, 4] * 2 + [0, 1]
    idx = rob.block_indices(5, 8, 2, np.random.default_rng(3))
    assert idx.min() >= 0 and idx.max() < 5 and (np.diff(idx.reshape(4, 2), axis=1) == 1).all()  # no wrap-around
    assert len(rob.block_indices(9, 7, 2, np.random.default_rng(3))) == 7
    want = stationary_indices(30, 30, 5, np.random.default_rng(4))
    assert rob.block_indices(30, 30, 5, np.random.default_rng(4), scheme="stationary").tolist() == want.tolist()
    for bad, match in [(dict(m=5, length=5, block=0), "block must be"), (dict(m=5, length=5, block=6), "block must be"),
                       (dict(m=5, length=5, block=2, scheme="loop"), "scheme must be")]:
        with pytest.raises(ValueError, match=match):
            rob.block_indices(rng=rng, **{"scheme": "moving", **bad})
    assert len(rob.block_indices(5, 5, 9, rng, scheme="stationary")) == 5  # a mean block can exceed the history


def test_synthetic_prices_rebuild_the_prices_from_resampled_days():
    prices = px(A=[100, 110, 99, 121], B=[50, 50, 60, 54], C=[1, 2, 3, np.nan])
    sp, so = rob.synthetic_prices(prices[["A", "B"]], block=4, rng=np.random.default_rng(0))
    assert so is None and sp.index.equals(prices.index) and sp.equals(prices[["A", "B"]]) is False
    pd.testing.assert_frame_equal(sp, prices[["A", "B"]], check_exact=False)
    # blocks of 1 session: each synthetic day applies one real daily return, to the first real row
    sp, _ = rob.synthetic_prices(prices[["A", "B"]], block=1, rng=np.random.default_rng(5))
    idx = rob.block_indices(4, 4, 1, np.random.default_rng(5))
    ret = prices[["A", "B"]].pct_change().fillna(0.0).to_numpy()
    assert sp.to_numpy() == pytest.approx(prices[["A", "B"]].iloc[0].to_numpy() * np.cumprod(1 + ret[idx], axis=0))
    # a column that starts later cuts the common sessions: 3 of the 4
    assert len(rob.synthetic_prices(prices, block=3, rng=np.random.default_rng(0))[0]) == 3
    # another length: business days from the first date
    longer, _ = rob.synthetic_prices(prices, block=2, rng=np.random.default_rng(0), length=7, scheme="stationary")
    assert longer.index.equals(pd.bdate_range(prices.index[0], periods=7)) and len(longer) == 7
    with pytest.raises(ValueError, match="length must be"):
        rob.synthetic_prices(prices, block=2, rng=np.random.default_rng(0), length=1)


def test_synthetic_opens_keep_the_open_close_ratio_of_the_resampled_day():
    prices = px(A=[100, 110, 99, 121], B=[50, 50, 60, 54])
    opens = prices * [0.98, 1.01]
    opens.iloc[1, 0] = np.nan  # a missing open stays missing: the simulator falls back to the close
    sp, so = rob.synthetic_prices(prices, block=4, rng=np.random.default_rng(0), opens=opens)
    pd.testing.assert_frame_equal(so, opens, check_exact=False)
    sp, so = rob.synthetic_prices(prices, block=1, rng=np.random.default_rng(2), opens=opens)
    idx = rob.block_indices(4, 4, 1, np.random.default_rng(2))
    assert (so / sp).to_numpy() == pytest.approx((opens / prices).to_numpy()[idx], nan_ok=True)


# ---------------------------------------------------------------- synthetic markets

def synthetic_setup():
    prices = random_prices(60, D=[np.nan] * 5 + [1.0] * 55)  # a column outside the trees, with a late start
    tree = root(if_(when("cumulative-return", "A", "gt", 0, asset("B"), lhs_window=5), other(asset("C"))))
    return prices, tree, {"s": tree, "bh": root(asset("A"))}


def test_a_block_as_long_as_the_series_reproduces_the_original():
    prices, tree, trees = synthetic_setup()
    got = rob.synthetic_test(trees, prices, paths=2, block=60)
    base = prices[["A", "B", "C"]]
    first = rob.first_ready(tree, base)
    assert first == prices.index[5] and got.columns.tolist() == ["s", "bh"] and len(got) == 2
    assert got["s"].tolist() == pytest.approx([rob.sharpe_metric(rob.simulate_tree(tree, base))] * 2, abs=1e-9)
    assert got["bh"].tolist() == pytest.approx(
        [rob.sharpe_metric(rob.simulate_tree(trees["bh"], base, start=first))] * 2, abs=1e-9)  # compared from `first`


def test_a_block_as_long_as_the_series_reproduces_the_original_trading_at_the_open():
    prices, tree, trees = synthetic_setup()
    opens = prices * np.random.default_rng(9).uniform(0.99, 1.01, prices.shape)
    got = rob.synthetic_test(trees, prices, paths=2, block=60, opens=opens, execution="next_open", cost=0.001,
                             metric=total_return)
    base = prices[["A", "B", "C"]]
    want = rob.simulate_tree(tree, base, opens=opens, execution="next_open", cost=0.001)
    assert got["s"].tolist() == pytest.approx([total_return(want)] * 2, abs=1e-9)
    with pytest.raises(ValueError, match="needs `opens`"):
        rob.synthetic_test(trees, prices, paths=1, block=60, execution="next_open")


def test_the_rule_runs_again_on_each_path():
    prices, tree, trees = synthetic_setup()
    got = rob.synthetic_test(trees, prices, paths=4, block=10, seed=11)
    sp, _ = rob.synthetic_prices(prices[["A", "B", "C"]].dropna(), block=10, rng=np.random.default_rng(11))
    # the first path of the same seed: the rule is applied to that path's prices
    want = rob._scores(list(trees.items()), sp, rob.sharpe_metric)
    assert got.iloc[0].tolist() == pytest.approx(want)
    assert got["s"].nunique() == 4  # not the same curve each time
    again = rob.synthetic_test(trees, prices, paths=4, block=10, seed=11)
    pd.testing.assert_frame_equal(got, again)
    assert not got.equals(rob.synthetic_test(trees, prices, paths=4, block=10, seed=12))
    stationary = rob.synthetic_test(trees, prices, paths=3, block=10, scheme="stationary")
    assert stationary.shape == (3, 2) and not stationary.equals(got.iloc[:3])
    longer = rob.synthetic_test(trees, prices, paths=2, block=10, length=90)
    assert longer.shape == (2, 2)


def test_synthetic_test_checks_its_inputs():
    prices, tree, trees = synthetic_setup()
    for kw, match in [(dict(paths=0), "paths must be"), (dict(block=0), "block must be"),
                      (dict(block=61), "block must be"), (dict(scheme="x"), "scheme must be"),
                      (dict(length=1), "length must be")]:
        with pytest.raises(ValueError, match=match):
            rob.synthetic_test(trees, prices, **{"paths": 1, "block": 10, **kw})
    with pytest.raises(ValueError, match="at least one tree"):
        rob.synthetic_test({}, prices)
    with pytest.raises(KeyError, match="missing prices"):
        rob.synthetic_test({"s": root(asset("Z"))}, prices)


# ---------------------------------------------------------------- simulate_tree and the inputs

def test_simulate_tree_starts_where_the_rule_is_ready():
    prices = daily_signal_prices()
    tree = window_tree("days")
    res = rob.simulate_tree(tree, prices)
    assert res.gross.equity.index[0] == prices.index[10] == rob.first_ready(tree, prices)
    assert rob.simulate_tree(tree, prices, start=prices.index[15]).gross.equity.index[0] == prices.index[15]
    assert rob.simulate_tree(tree, prices, start=prices.index[2]).gross.equity.index[0] == prices.index[10]
    assert rob.simulate_tree(tree, prices, tax_rate=0.15, cost=0.001).net.equity.index[0] == prices.index[10]
    opens = prices * 0.999
    assert rob.simulate_tree(tree, prices, opens=opens, execution="next_open").gross.equity.index[0] == prices.index[10]


def test_inputs_that_cannot_work_say_what_is_wrong():
    prices = daily_signal_prices()
    with pytest.raises(ValueError, match="needs `opens`"):
        rob.simulate_tree(window_tree("days"), prices, execution="next_open")
    never = root(if_(when("cumulative-return", "A", "gt", 0, asset("B"), lhs_window=99), other(asset("C"))))
    with pytest.raises(ValueError, match="no session where every condition"):
        rob.first_ready(never, prices)
    with pytest.raises(ValueError, match="mode must be"):
        rob.variants(window_tree("days"), mode="random")
    with pytest.raises(ValueError, match="n must be"):
        rob.variants(window_tree("days"), n=0)
    with pytest.raises(ValueError, match="no node at path"):
        rob._node(window_tree("days"), (0, "x"))
