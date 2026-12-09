"""The dynamic rules of study static-leverage/003: the registered grid, the numpy optimisers against brute force, every family on a synthetic
panel (weights valid, no look-ahead), the ridge, and the walk-forward selection, all offline."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import dynamic as D  # noqa: E402
import optim as O  # noqa: E402

from oq_tools.core.backtest import stats  # noqa: E402

META = yaml.safe_load((STUDY / "meta.yaml").read_text())
RNG = np.random.default_rng(0)


def rcov(k=5):
    A = RNG.normal(size=(k, k))
    return (A @ A.T) * 0.02 + np.eye(k) * 0.01


def brute(f, cap, k=5, n=60000):
    best = np.inf
    for alpha in (0.2, 1.0, 5.0):
        w = RNG.dirichlet(np.full(k, alpha), n)
        w = w[(w <= cap + 1e-12).all(1)]
        if len(w):
            best = min(best, f(w).min())
    return best


# ---- the grid ---------------------------------------------------------------------------------------

def test_the_grid_has_944_registered_rules_938_rebuilt():
    g = D.grid()
    assert len(g) == META["dynamic"]["counts"]["ids"] == 944
    assert len({c.id for c in g}) == 944
    assert sum(c.legacy for c in g) == 6 == META["dynamic"]["counts"]["not_rebuilt_gbm"]
    assert all(c.id.startswith(c.family + "|") for c in g)
    assert all("model=gbm" in c.id for c in g if c.legacy)
    per_family = {f: sum(c.family == f for c in g) for f in D.FAMILIES}
    assert per_family["mom_rel"] == 3 * 7 * 3 * 2 - 3 * 1 * 2 * 1 + 0 and per_family["ml"] == 12 and per_family["regime"] == 120
    assert sum(per_family.values()) == 944
    assert "regime|signal=sma8|on=R40G60|off=ZMIX" in {c.id for c in g}
    assert "risk|method=hrp|window=36|est=ewma|cap=0.4" in {c.id for c in g}


def test_a_legacy_rule_is_refused():
    ctx = panel_ctx()
    with pytest.raises(ValueError, match="not rebuilt"):
        D.ml(ctx, 100, "gbm", "exp", "top2")


# ---- the optimisers --------------------------------------------------------------------------------

@pytest.mark.parametrize("cap", [1.0, 0.4, 0.5])
def test_optimisers_against_random_feasible_points(cap):
    S, mu = rcov(), RNG.normal(0.05, 0.1, 5)
    quad = lambda W, M: np.einsum("ni,ij,nj->n", W, M, W)  # noqa: E731
    w = O.min_var(S, cap)
    assert w.sum() == pytest.approx(1) and (w >= -1e-9).all() and (w <= cap + 1e-9).all()
    assert w @ S @ w <= brute(lambda W: quad(W, S), cap) + 1e-9
    w = O.max_sharpe(np.abs(mu) + 0.01, S, cap)
    m = np.abs(mu) + 0.01
    assert -(w @ m) / np.sqrt(w @ S @ w) <= brute(lambda W: -(W @ m) / np.sqrt(quad(W, S)), cap) + 1e-9
    w = O.max_div(S, cap)
    sd = np.sqrt(np.diag(S))
    assert -(w @ sd) / np.sqrt(w @ S @ w) <= brute(lambda W: -(W @ sd) / np.sqrt(quad(W, S)), cap) + 1e-9
    for obj in ("u2", "u5", "u10"):
        g = float(obj[1:])
        w = O.mean_var(mu, S, obj, cap)
        assert w.sum() <= 1 + 1e-9 and (w >= -1e-9).all() and (w <= cap + 1e-9).all()
        util = lambda W: -(W @ mu - g / 2 * quad(W, S))  # noqa: E731
        Wr = RNG.dirichlet(np.full(6, 1.0), 60000)[:, :5]
        Wr = Wr[(Wr <= cap).all(1)]
        assert util(w[None])[0] <= util(Wr).min() + 1e-9


def test_max_sharpe_with_no_positive_mean_is_minimum_variance():
    S = rcov()
    np.testing.assert_allclose(O.max_sharpe(-np.ones(5), S, 0.5), O.min_var(S, 0.5))


def test_a_box_that_cannot_hold_the_budget_is_refused():
    with pytest.raises(ValueError, match="no feasible"):
        O.min_var(np.eye(3), 0.2)


def test_erc_equalises_risk_contributions_and_hrp_of_two_assets_is_inverse_variance():
    S = rcov()
    w = O.erc(S)
    rc = w * (S @ w)
    assert w.sum() == pytest.approx(1) and np.ptp(rc) < 1e-8 * rc.mean()
    np.testing.assert_allclose(O.hrp(np.diag([0.04, 0.01])), [0.2, 0.8])
    h = O.hrp(S)
    assert h.sum() == pytest.approx(1) and (h > 0).all()


def test_cap_weights_spreads_the_excess():
    w = O.cap_weights(np.array([0.7, 0.2, 0.1]), 0.4)
    np.testing.assert_allclose(w, [0.4, 0.4, 0.2])
    assert w.sum() == pytest.approx(1) and w.max() <= 0.4 + 1e-12
    np.testing.assert_allclose(O.cap_weights(np.array([0.3, 0.3, 0.4]), 0.5), [0.3, 0.3, 0.4])


def test_ridge_is_the_closed_form_with_standardised_columns_and_an_intercept():
    X, y = RNG.normal(size=(80, 4)) * [1, 5, 0.2, 1] + [0, 3, 1, 0], RNG.normal(size=80)
    X[:, 3] = 2.0                                                    # a constant column carries no weight
    pred = D.ridge_fit(X, y)(X[:5])
    mu, sd = X.mean(0), np.where(X.std(0) == 0, 1.0, X.std(0))
    Z = (X - mu) / sd
    coef = np.linalg.solve(Z.T @ Z + np.eye(4), Z.T @ (y - y.mean()))
    np.testing.assert_allclose(pred, Z[:5] @ coef + y.mean())
    assert coef[3] == pytest.approx(0.0, abs=1e-12)


# ---- the rules on a panel --------------------------------------------------------------------------

N_DAYS = 3000
DAYS = pd.bdate_range("1999-12-31", periods=N_DAYS)


def panel(seed: int = 0, n: int = N_DAYS) -> pd.DataFrame:
    r = np.random.default_rng(seed).normal(0.0004, 0.01, (n, 6))
    r[:, 5] = 0.0001                                                  # T-bills
    lv = 100 * np.cumprod(1 + r, axis=0)
    out = pd.DataFrame(lv, DAYS[:n], list(D.ASSETS))
    out["SPY"] = 100 * np.cumprod(1 + np.random.default_rng(seed + 1).normal(0.0004, 0.011, n))
    return out


def panel_ctx(seed: int = 0) -> "D.Context":
    return D.Context(panel(seed))


REPRESENTATIVE = ["mom_rel|score=ret|L=3|k=2|weight=iv", "mom_rel|score=skip|L=6|k=1|weight=ew", "mom_rel|score=retvol|L=6|k=3|weight=iv",
                  "mom_abs|signal=excess|L=6|cut=prorata|base=ZAV", "mom_abs|signal=sma|L=10|cut=cash|base=NOB", "dual_mom|L=9|k=2|weight=iv",
                  "risk|method=iv|window=12|est=sample|cap=0.4", "risk|method=erc|window=12|est=ewma|cap=1.0", "risk|method=minvar|window=24|est=sample|cap=0.4",
                  "risk|method=maxdiv|window=36|est=sample|cap=1.0", "risk|method=hrp|window=6|est=sample|cap=1.0",
                  "mv|L=36|shrink=0.5|cov=12|obj=maxsharpe|cap=0.5", "mv|L=24|shrink=0|cov=36|obj=u5|cap=1.0",
                  "vol_target|target=0.1|est=ewma21|base=EW", "vol_target|target=0.12|est=r63|base=NOB",
                  "regime|signal=sma8|on=R40G60|off=ZMIX", "regime|signal=dd15|on=NOB|off=CASH", "regime|signal=vol80|on=HALF|off=ZMIX50",
                  "corr_gate|L=12|to=prorata|base=ZAV", "corr_gate|L=36|to=GDE|base=ZMIX", "dd_control|Y=0.5|X=0.1|base=EVEN",
                  "regime_vt|on=NOB|off=ZMIX|target=0.15|est=r63", "mom_vt|L=6|k=2|target=0.15", "risk_vt|method=erc|window=12|target=0.12",
                  "ml|model=ridge|train=exp|map=top2", "ml|model=ridge|train=roll120|map=prop", "ml|model=ridge|train=exp|map=mv5"]


def by_id(i: str) -> "D.Config":
    return next(c for c in D.grid() if c.id == i)


def test_every_family_has_a_representative_and_every_one_gives_valid_weights():
    ctx = panel_ctx()
    assert {by_id(i).family for i in REPRESENTATIVE} == set(D.FAMILIES)
    decisions = ctx.month_last[::7]
    for i in REPRESENTATIVE:
        W = D.target_weights(by_id(i), ctx, decisions)
        valid = ~np.isnan(W).any(1)
        assert valid.any(), i                                          # the rule speaks at some point
        assert (W[valid] >= -1e-12).all() and np.allclose(W[valid].sum(1), 1), i
        assert np.isnan(W[~valid]).all(), i                           # a rule with no history gives nothing, not a half answer


def test_no_rule_looks_at_the_future():
    base = panel_ctx()
    cut = 2400
    decisions = base.month_last[(base.month_last > 1400) & (base.month_last < cut)][::9]
    changed = panel(0)
    rng = np.random.default_rng(5)
    changed.iloc[cut:, :] = changed.iloc[cut:, :] * rng.uniform(0.5, 2, (N_DAYS - cut, 7))      # rewrite everything after the cut
    other = D.Context(changed)
    for i in REPRESENTATIVE:
        a = D.target_weights(by_id(i), base, decisions)
        b = D.target_weights(by_id(i), other, decisions)
        np.testing.assert_allclose(a, b, err_msg=i, equal_nan=True)


def test_regime_rule_reads_the_moving_average_of_spy():
    ctx = panel_ctx()
    d = int(ctx.month_last[60])
    state = ctx.spy[d] > ctx.sma(d, 21 * 8)[-1]
    w = D.regime(ctx, d, "sma8", "R40G60", "ZMIX")
    np.testing.assert_allclose(w, D.vec("R40G60" if state else "ZMIX"))
    assert D.regime(ctx, 100, "sma8", "R40G60", "ZMIX") is None        # fewer than 8 months of history


def test_momentum_picks_the_top_scores_and_vol_target_scales_to_cash():
    ctx = panel_ctx()
    d = int(ctx.month_last[40])
    r = ctx.ret(d, 3)[:5]
    w = D.mom_rel(ctx, d, "ret", 3, 2, "ew")
    assert set(np.flatnonzero(w[:5] > 0)) == set(np.argsort(-r)[:2]) and w[:5].sum() == pytest.approx(1) and w[5] == pytest.approx(0)
    v = D.vol_target(ctx, d, 0.001, "r63", "ZMIX")                     # a target far under the mix's volatility
    assert v[5] > 0.5 and v.sum() == pytest.approx(1)
    v = D.vol_target(ctx, d, 5.0, "r63", "ZMIX")                       # a target far above it: fully invested
    np.testing.assert_allclose(v, D.vec("ZMIX"))


def test_fallback_holds_the_base_mix_or_zmix():
    W = np.full((3, 6), np.nan)
    W[1] = D.vec("HALF")
    out = D.fallback(by_id("mom_abs|signal=excess|L=6|cut=prorata|base=NOB"), W)
    np.testing.assert_allclose(out[0], D.vec("NOB"))
    np.testing.assert_allclose(out[1], D.vec("HALF"))
    np.testing.assert_allclose(D.fallback(by_id("regime|signal=sma8|on=NOB|off=CASH"), W)[2], D.vec("ZMIX"))


def test_base_equity_restores_the_mix_at_month_ends():
    ctx = panel_ctx()
    eq = ctx.base_equity("ZMIX")
    w = D.vec("ZMIX")
    e = ctx.month_last[3]
    f = ctx.month_last[4]
    assert eq[e + 1] / eq[e] == pytest.approx(1 + w @ (ctx.A[e + 1] / ctx.A[e] - 1))
    assert eq[f] / eq[e] == pytest.approx(((ctx.A[e + 1:f + 1] / ctx.A[e]) @ w)[-1])


def test_ml_trains_only_on_months_that_have_closed():
    ctx = panel_ctx()
    ends, X, y = D._ml_table(ctx)
    dec = ctx.month_last[(ctx.index.month[ctx.month_last] == 12)]
    D_ = int(dec[-1])
    f = D._ml_model(ctx, "exp", D_)
    assert f is not None
    # the model at D does not change when everything after D changes
    changed = panel(0)
    changed.iloc[D_ + 1:, :] *= 3
    ctx2 = D.Context(changed)
    f2 = D._ml_model(ctx2, "exp", D_)
    x = D._features_at(ctx, ctx.month_last[ctx.month_last <= D_][-1])
    np.testing.assert_allclose(f(x), f2(x))
    assert D._ml_model(panel_ctx(), "exp", int(dec[0])) is None        # under 60 months of samples


# ---- the walk-forward ------------------------------------------------------------------------------

def test_cum_stats_equals_the_backtest_stats():
    r = np.random.default_rng(3).normal(0.0005, 0.01, 400)
    eq = np.r_[1.0, np.cumprod(1 + r)]
    dates = pd.bdate_range("2000-01-03", periods=401)
    rf = np.r_[0.0, np.full(400, 0.0001)]
    got = D.cum_stats(eq, rf, dates, np.array([100, 400]))
    for row, a in zip(got, (100, 400)):
        s = stats(pd.Series(eq[:a + 1], dates[:a + 1]), float(eq[a]), rf[1:a + 1], 1.0)
        assert row[0] == pytest.approx(s["cagr"] / 100, abs=1e-10)
        assert row[1] == pytest.approx(s["max_drawdown"] / 100, abs=1e-10)
        assert row[2] == pytest.approx(s["sharpe"], abs=1e-9)


def test_choose_c1_filters_on_drawdown_then_takes_the_best_cagr_and_c2_the_best_sharpe():
    # 3 rules x 2 decisions x (cagr, drawdown, sharpe)
    st = np.array([[[0.10, -0.20, 0.5], [0.10, -0.50, 0.5]],
                   [[0.20, -0.45, 0.9], [0.12, -0.20, 0.4]],
                   [[0.15, -0.30, 0.7], [0.30, -0.60, 1.2]]])
    spy_dd = np.array([-0.40, -0.40])
    np.testing.assert_array_equal(D.choose(st, spy_dd, "c1"), [2, 1])    # the rule with the best CAGR among those not worse than SPY
    np.testing.assert_array_equal(D.choose(st, np.array([-0.40, -0.10]), "c1"), [2, -1])      # nothing qualifies: the reference mix
    np.testing.assert_array_equal(D.choose(st, spy_dd, "c2"), [1, 2])
    st[:, :, 2] = np.nan
    np.testing.assert_array_equal(D.choose(st, spy_dd, "c2"), [-1, -1])
    tie = np.zeros((2, 1, 3))
    tie[:, 0] = [0.1, -0.1, 0.5]
    assert D.choose(tie, np.array([-0.5]), "c1")[0] == 0               # the first of a tie


def test_stitch_uses_the_choice_of_the_last_december():
    years = np.array([2005, 2006])
    choice = np.array([0, -1])
    W = np.stack([np.full((6, 2), 0.1), np.full((6, 2), 0.9)])        # 2 rules x 6 decisions x 2 assets
    ref = np.array([7.0, 7.0])
    dec_year = np.array([2005, 2006, 2006, 2006, 2006, 2007])
    is_dec = np.array([True, False, False, False, True, False])
    out = D.stitch(choice, years, W, ref, dec_year, is_dec)
    np.testing.assert_allclose(out[:, 0], [0.1, 0.1, 0.1, 0.1, 7.0, 7.0])
    early = D.stitch(choice, years, W, ref, np.array([2004, 2005]), np.array([False, False]))
    assert np.isnan(early).all()                                       # before the first December nothing is chosen yet
