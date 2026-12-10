"""The rules of study composer/001 on synthetic data (offline): the assembly of the M4, M4X, M4U and M4UX, the selectors, the
242 configurations, the metrics, the acceptance protocol, the paired bootstrap and the hypotheses' verdicts. Every expected
number is worked out by hand from the weights and prices built in the test."""

import base64
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

IDX5 = pd.bdate_range("2024-01-01", periods=5)
ALL = ["QQQ", "SPY", "SHY", "BIL", "BND", "IEF", "TLT", "QLD", "TQQQ", "SSO", "PSQ", "ZROZ", "GLD", "TMF", "UUP", "TECL",
       "SOXL", "ROM", "USD", "QID", "SQQQ", "SGOV", "KMLM"]
RULE_COLS = ["QQQ", "QLD", "SPY", "PSQ", "SHY", "BIL"]


def rows(*dicts, idx=IDX5):
    return pd.DataFrame(list(dicts), index=idx[:len(dicts)]).fillna(0.0)


def panel(n=300, seed=0, start="2018-01-01"):
    idx = pd.bdate_range(start, periods=n)
    rng = np.random.default_rng(seed)
    closes = pd.DataFrame({t: 100 * np.cumprod(1 + rng.normal(0.0004, 0.01, n)) for t in ALL}, idx)
    rw = {}
    for k in (*C.M4, "AC"):
        w = rng.dirichlet(np.ones(len(RULE_COLS)), size=n)
        rw[k] = pd.DataFrame(w, idx, RULE_COLS)
    return C.Panel(closes, closes.shift(1).fillna(closes.iloc[0]), pd.Series(0.0001, idx), rw, idx[10], idx[-1])


# ---- assembly ---------------------------------------------------------------------------------------------------------
def test_lever_moves_one_step_and_never_two():
    W = rows({"QQQ": .4, "QLD": .2, "SPY": .2, "BIL": .2})
    full = C.lever(W)
    assert full.iloc[0].to_dict() == pytest.approx({"QLD": .4, "TQQQ": .2, "SSO": .2, "BIL": .2})
    assert "QQQ" not in full and "SPY" not in full
    half = C.lever(W, 0.5).iloc[0].to_dict()
    assert half == pytest.approx({"QLD": .3, "TQQQ": .1, "QQQ": .2, "SSO": .1, "SPY": .1, "BIL": .2})
    assert C.lever(W, 0.0).equals(W)
    only = C.lever(W, 1.0, ("QLD",)).iloc[0].to_dict()
    assert only == pytest.approx({"QQQ": .4, "TQQQ": .2, "SPY": .2, "BIL": .2})


def test_mix_sums_the_trees_with_scalar_or_daily_weights():
    rw = {k: rows({"QQQ": 1.0}) for k in C.M4}
    assert C.mix(rw)["QQQ"].iloc[0] == pytest.approx(1.0)
    rw["R1"] = rows({"SPY": 1.0})
    m = C.mix(rw, {"R1": 0.5, "R2": pd.Series(0.5, IDX5[:1])})
    assert m.iloc[0].to_dict() == pytest.approx({"SPY": .5, "QQQ": .5})


def test_exposure_is_weight_times_leverage():
    W = rows({"QQQ": .2, "QLD": .2, "TQQQ": .1, "PSQ": .1, "BIL": .4})
    assert C.exposure(W).iloc[0] == pytest.approx(.2 + .4 + .3 - .1)


CASES = [  # B > 2, B = 2, B = 3, 0 <= B < 2, B < 0 (version l)
    ({"QLD": .6, "QQQ": .2, "BIL": .2}, {"TQQQ": .2, "QLD": .8}, 2.2),
    ({"QQQ": .5, "SPY": .5}, {"QLD": 1.0}, 2.0),
    ({"QLD": 1.0}, {"TQQQ": 1.0}, 3.0),
    ({"QQQ": .25, "BIL": .75}, {"QLD": .25, "BIL": .75}, .5),
    ({"PSQ": .3, "QQQ": .1, "BIL": .6}, {"PSQ": .1, "BIL": .9}, -.1),
]


def test_consolidate_builds_the_net_exposure_with_the_fewest_etfs():
    out = C.consolidate(rows(*[c[0] for c in CASES]), "l")
    for i, (_, want, B) in enumerate(CASES):
        got = out.iloc[i]
        assert got.sum() == pytest.approx(1.0)
        assert {k: v for k, v in got.items() if v > 1e-12} == pytest.approx(want)
    assert C.exposure(out).tolist() == pytest.approx([c[2] for c in CASES])


def test_consolidate_one_step_down_for_the_unleveraged_version():
    out = C.consolidate(rows({"QLD": .5, "QQQ": .5}, {"QQQ": .4, "BIL": .6}), "u")
    assert out.iloc[0][["QLD", "QQQ"]].tolist() == pytest.approx([.5, .5])     # B = 1.5 > 1: QLD = B - 1, QQQ = 2 - B
    assert out.iloc[1][["QQQ", "BIL"]].tolist() == pytest.approx([.4, .6])     # B = 0.4: QQQ = B
    assert C.exposure(out).iloc[0] == pytest.approx(1.5)


def test_tqqq_only_keeps_the_exposure_and_equals_the_variant():
    cons = C.consolidate(rows(*[c[0] for c in CASES]), "l")
    only = C.tqqq_only(cons)
    assert "QLD" not in only and only.sum(axis=1).tolist() == pytest.approx([1.0] * 5)
    assert C.exposure(only).tolist() == pytest.approx(C.exposure(cons).tolist())
    assert only["TQQQ"].tolist() == pytest.approx([x[2] / 3 if x[2] > 0 else 0 for x in CASES])
    var = C.variant(rows(*[c[0] for c in CASES]), up="tqqq")
    assert var["TQQQ"].tolist() == pytest.approx(only["TQQQ"].tolist())
    assert var["PSQ"].tolist() == pytest.approx(only["PSQ"].tolist())


def test_variants_change_the_up_leg_the_inverse_and_the_hedge():
    W = rows({"QLD": 1.0}, {"PSQ": .5, "QQQ": .1, "BIL": .4})
    assert C.variant(W, up="qld").iloc[0]["QLD"] == pytest.approx(1.0)               # B = 3 capped at 2: QLD = 1
    qid = C.variant(W, inv="QID").iloc[1]                                          # B = 0.2 - 0.5 = -0.3: QID = 0.15
    assert qid["QID"] == pytest.approx(.15) and "PSQ" not in C.variant(W, inv="QID")
    sq = C.variant(W, inv="SQQQ", k=3.0).iloc[1]                                   # B = 0.2 - 1.5 = -1.3: SQQQ = 1.3 / 3
    assert sq["SQQQ"] == pytest.approx(1.3 / 3)
    assert "PSQ" not in C.variant(W, no_inv=True) and C.variant(W, no_inv=True).iloc[1]["BIL"] == pytest.approx(1.0)


# ---- selectors --------------------------------------------------------------------------------------------------------
def test_trend_sends_the_defense_to_the_asset_while_above_its_average():
    idx = pd.bdate_range("2024-01-01", periods=6)
    Cl = pd.DataFrame({"ZROZ": [100, 102, 104, 103, 100, 99.0]}, idx)
    W = pd.DataFrame({"TQQQ": .7, "SHY": .2, "BIL": .1}, idx)
    out = C.with_defense(W, C.trend(Cl, "ZROZ", 3))
    assert out["ZROZ"].tolist() == pytest.approx([0, 0, .3, 0, 0, 0])               # only session 2 is above its 3-day mean
    assert out["BIL"].tolist() == pytest.approx([.3, .3, 0, .3, .3, .3])
    assert "SHY" not in out and out["TQQQ"].eq(.7).all()
    assert C.with_defense(W, None).sum(axis=1).eq(.7).all()                         # idle cash
    assert C.defense_to(W, "IEF")["IEF"].tolist() == pytest.approx([.3] * 6)


def test_corr_and_momentum_selectors():
    idx = pd.bdate_range("2024-01-01", periods=8)
    spy = np.array([100, 101, 100, 102, 101, 103, 102, 104.0])
    Cl = pd.DataFrame({"SPY": spy, "TLT": 200 - spy, "IEF": np.linspace(100, 120, 8), "BIL": np.linspace(100, 101, 8),
                       "GLD": np.linspace(100, 90, 8)}, idx)
    neg = C.corr(Cl, "IEF", 4)
    assert neg.loc[idx[-1], "IEF"] == 1.0 and neg.iloc[0].tolist() == [0.0, 1.0]       # perfectly anti-correlated; no data: BIL
    m = C.mom(Cl, ["BIL", "IEF", "GLD"], 3)
    assert m.loc[idx[-1]].idxmax() == "IEF" and m.iloc[0].idxmax() == "BIL"


# ---- risk layer, confirmation, PSQ ------------------------------------------------------------------------------------
def test_scale_risk_sends_the_cut_to_bil():
    W = rows({"QQQ": .6, "BIL": .4})
    out = C.scale_risk(W, pd.Series(.5, IDX5[:1]))
    assert out.iloc[0].to_dict() == pytest.approx({"QQQ": .3, "BIL": .7})
    assert C.scale_risk(rows({"QQQ": .6}), pd.Series(.5, IDX5[:1])).iloc[0]["BIL"] == pytest.approx(.3)


def test_confirm_adopts_a_target_after_k_equal_closes():
    W = pd.DataFrame({"A": [1, 1, 2, 2, 2, 3.0], "B": [0, 0, 1, 1, 1, 2.0]}, pd.bdate_range("2024-01-01", periods=6))
    assert C.confirm(W, 2)["A"].tolist() == [1, 1, 1, 2, 2, 2]
    assert C.confirm(W, 1)["A"].tolist() == W["A"].tolist()


def test_vol_target_and_drawdown_cut_scale_only_the_risk_assets():
    P = panel(120)
    W = pd.DataFrame({"QQQ": .8, "BIL": .2}, P.C.index)
    vt = C.vol_target(P, W, 1e-6)                                       # a tiny target: the risk is cut to the floor of the clip
    assert vt["QQQ"].iloc[-1] < .8 and vt.sum(axis=1).sub(1).abs().max() < 1e-9
    dd = C.dd_cut(P, W, 1e-9)                                           # any loss starts the cut; it goes back above -X/2 = -5e-10
    assert set(np.round(dd["QQQ"].unique(), 6)) <= {.8, .4} and (dd["QQQ"] == .4).any()
    off = C.dd_cut(P, W, 0.99)
    assert off["QQQ"].eq(.8).all()


def test_psq_variant_moves_the_inverse_leg_of_r4_only():
    P = panel(260)
    zero = pd.DataFrame(0.0, P.C.index, RULE_COLS)
    r4 = zero.copy()
    r4["PSQ"], r4["QLD"] = .5, .5
    P.RW = {**{k: zero for k in C.M4}, "R4": r4}
    P.C["SPY"] = np.linspace(100, 200, 260)                             # above its SMA200 only from session 199 on
    cash = C.psq_variant(P, "cash")
    assert cash["BIL"].eq(.125).all() and cash["PSQ"].eq(0).all() and cash["QLD"].eq(.125).all()
    rem = C.psq_variant(P, "remove")
    assert rem["QQQ"].iloc[-1] == pytest.approx(.125) and rem["SHY"].iloc[-1] == 0
    assert rem["SHY"].iloc[5] == pytest.approx(.125) and rem["QQQ"].iloc[5] == 0


def test_rule_schemes_weigh_by_past_risk_and_are_cached():
    P = panel(400, seed=1)
    for scheme, L in (("invvol", 63), ("erc", 63), ("invdd", None), ("invdd", 300)):
        w = C.rule_scheme(P, scheme, L)
        s = pd.DataFrame(w).sum(axis=1)
        assert s.sub(1).abs().max() < 1e-9 and (pd.DataFrame(w) >= 0).all().all()
        assert w is C.rule_scheme(P, scheme, L)
    early = pd.DataFrame(C.rule_scheme(P, "invvol", 63)).iloc[0]
    assert early.tolist() == pytest.approx([.25] * 4)                   # before any history: equal weight
    # a rule with no volatility at all gets the floor, so the weights stay finite
    flat = P.RW["R1"].copy()
    flat[:] = 0.0
    flat["BIL"] = 1.0
    P2 = panel(400, seed=1)
    P2.RW = {**P2.RW, "R1": flat}
    assert np.isfinite(pd.DataFrame(C.rule_scheme(P2, "invvol", 63)).to_numpy()).all()


def test_erc_equalises_risk_contributions():
    S = np.diag([0.04, 0.09, 0.16, 0.25])
    x = C._erc(S)
    rc = x * (S @ x)
    assert x.sum() == pytest.approx(1.0) and rc.max() / rc.min() == pytest.approx(1.0, rel=1e-3)
    assert x[0] > x[3]                                                  # the calmest rule gets the most


# ---- configurations ---------------------------------------------------------------------------------------------------
def test_there_are_242_configurations_and_the_registered_counts():
    cfgs = C.configs()
    assert len(cfgs) == C.META["n_trials"] == 242
    counts = C.family_counts(cfgs)
    assert counts == {k: v for k, v in C.META["configs"]["counts"].items() if k != "total"} and sum(counts.values()) == 242
    keys = [c.key for c in cfgs]
    assert len(set(keys)) == 242
    assert {C.REF["u"], C.REF["l"], *C.NAMED.values()} <= set(keys)


def test_each_family_has_its_registered_grid():
    cfgs = C.configs()
    g = lambda fam, grp, v="l": [c.param for c in cfgs if c.family == fam and c.group == grp and c.version == v]  # noqa: E731
    assert g("F1", "inv_vol") == [63, 76, 91, 109, 131, 157, 188, 226, 271] == g("F1", "erc")
    assert g("F1", "inv_maxdd_window") == [504, 605, 726, 871, 1045]
    assert g("F2", "remap") == [0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0] and g("F2", "cash", "u") == [0.5, 0.6, 0.7, 0.8, 0.9]
    assert g("F3", "min_change") == [0.01, 0.05, 0.10, 0.20, 0.30, 0.55] and g("F3", "confirm") == [2, 3, 5]
    assert g("F6", "vol_target", "l")[0] == 0.2 and g("F6", "vol_target", "u")[0] == 0.1 and len(g("F6", "dd_cut")) == 6
    assert g("F8", "m4ux_sma") == [167, 200, 240] and len(g("F8", "m4ux_variants")) == 8
    assert not [c for c in cfgs if c.family == "F8" and c.version != "l"]
    assert not [c for c in cfgs if c.group == "remap" and c.version != "l"]
    assert [c.parametric for c in cfgs if c.group == "m4ux_sma"] == [True] * 3
    assert not [c for c in cfgs if c.group in ("sector",) and c.long] and not [c for c in cfgs if c.group.startswith("mom5") and c.long]


def test_labels_hold_no_rule_name_and_no_rule_text():
    banned = [base64.b64decode(x).decode().lower() for x in ("UG9wIEJvdA==", "QmVhdCBUaGUgTWFya2V0", "U2ltcGxlIFMmUA==",
                                                             "RlRMVA==", "QW50aS1jaG9w")]
    text = " ".join(c.key.lower() for c in C.configs()) + " " + (STUDY / "src" / "core.py").read_text().lower()
    assert not [b for b in banned if b in text.replace("\n", " ")]


@pytest.fixture(scope="module")
def small():
    return panel(420, seed=3)


def test_every_configuration_builds_valid_weights(small):
    """Non-negative weights summing to at most 1 for the simulator, whatever the tree's weights are."""
    for cfg in C.configs():
        W = cfg.build(small)
        v = W.to_numpy(float)
        assert np.isfinite(v).all(), cfg.key
        assert v.min() >= -1e-9 and v.sum(axis=1).max() <= 1 + 1e-6, cfg.key


def test_the_reference_builds_are_the_registered_assemblies(small):
    cfgs = {c.key: c for c in C.configs()}
    m4 = cfgs[C.REF["u"]].build(small)
    pd.testing.assert_frame_equal(m4, C.mix(small.RW)[m4.columns], check_names=False)
    m4x = cfgs[C.REF["l"]].build(small)
    assert (C.exposure(m4x) >= C.exposure(m4) - 1e-9).all()
    ux = cfgs[C.M4UX_KEY].build(small)
    assert set(ux.columns) <= {"TQQQ", "PSQ", "ZROZ", "BIL"}
    assert C.exposure(ux).sub(C.exposure(C.mix(small.RW).pipe(C.consolidate, "l"))).abs().max() < 1e-9
    const = cfgs[C.NAMED["CONST"]].build(small)
    assert (const.nunique() <= 1).all() and const.iloc[0].sum() == pytest.approx(1.0)


# ---- metrics ----------------------------------------------------------------------------------------------------------
def tiny_panel(prices):
    idx = pd.bdate_range("2024-01-01", periods=len(prices))
    Cl = pd.DataFrame({"X": prices}, idx, dtype=float)
    return C.Panel.__new__(C.Panel), Cl, idx


def test_stats_on_a_hand_made_curve(small):
    n = 253
    idx = pd.bdate_range("2024-01-01", periods=n)
    P = small
    P = C.Panel(pd.DataFrame({"X": 2.0 ** (np.arange(n) / 252)}, idx), pd.DataFrame({"X": 2.0 ** (np.arange(n) / 252)}, idx),
                pd.Series(0.0, idx), {k: pd.DataFrame({"QQQ": 1.0}, idx) for k in C.M4}, idx[0], idx[-1])
    res = C.run(pd.DataFrame({"X": 1.0}, idx), P, idx[0], cost=0.0, tax=0.0, exec="close")
    s = C.stats(res, P.rf)
    eq = res.net.equity
    assert s["cagr"] == pytest.approx(eq.iloc[-1] / eq.iloc[0] - 1) and s["cagr"] == pytest.approx(1.0, rel=0.02)
    assert s["dd_ir"] == 0.0 and s["turns"] == pytest.approx(res.gross.trade_days)
    assert s["cagr_ir"] == pytest.approx(s["cagr"], rel=0.02)
    r = eq.pct_change().iloc[1:]
    assert s["sh_ir"] == pytest.approx(C.sharpe(r))            # no T-bill: the Sharpe of the net return
    assert (C.net_returns(res) == r).all()


def test_drawdown_and_crash_returns_read_the_net_curve():
    idx = pd.bdate_range("2020-02-10", periods=60)
    eq = pd.Series(np.r_[np.linspace(100, 120, 20), np.linspace(120, 60, 20), np.linspace(60, 90, 20)], idx)
    q = C.crash_returns(eq)
    assert set(q) == {"q_covid", "q_bear22", "q_tariffs25"} and np.isnan(q["q_bear22"])
    a, b = C.CRASHES["covid"]
    seg = eq.loc[a:b]
    assert q["q_covid"] == pytest.approx(seg.iloc[-1] / seg.iloc[0] - 1)


def test_evaluate_reads_every_window_and_the_tax_restarts(small, monkeypatch):
    idx = small.C.index
    monkeypatch.setattr(C, "START", idx[100])
    monkeypatch.setattr(C, "END", idx[-1])
    monkeypatch.setattr(C, "IS_END", idx[200])
    monkeypatch.setattr(C, "OOS_START", idx[201])
    monkeypatch.setattr(C, "LONG_START", idx[60])
    monkeypatch.setattr(C, "PRE_END", idx[99])
    monkeypatch.setattr(C, "ERAS", {"a": (idx[60], idx[150]), "b": (idx[151], idx[-1])})
    monkeypatch.setattr(C, "CRASHES", {"covid": (idx[120], idx[140])})
    cfgs = {c.key: c for c in C.configs()}
    row, r = C.evaluate(cfgs[C.REF["l"]], small, small)
    for k in ("cagr", "cagr_ir", "sh", "sh_ir", "dd_ir", "turnover", "turns", "is_sh_ir", "oos_dd_ir", "long_cagr_ir", "pre_sh_ir",
              "era_a_sh_ir", "era_b_sh_ir", "q_covid", "exposure"):
        assert np.isfinite(row[k]), k
    assert row["key"] == C.REF["l"] and len(r) == len(idx[100:]) - 1
    short, _ = C.evaluate(cfgs["F8|sector|QLD->USD|l"], small, small)
    assert "long_sh_ir" not in short and "pre_sh_ir" not in short
    mc, _ = C.evaluate(cfgs["F3|min_change|0.3|u"], small, None)
    assert "long_sh_ir" not in mc


def test_sim_args_turns_monthly_into_the_first_session_of_each_month():
    idx = pd.bdate_range("2024-01-01", periods=70)
    kw = C.sim_args({"schedule": "monthly"}, idx)
    assert list(kw["schedule"]) == [idx[0], pd.Timestamp("2024-02-01"), pd.Timestamp("2024-03-01"),
                                  pd.Timestamp("2024-04-01")] and kw["min_change"] == 1e-9
    assert C.sim_args({"min_change": .3}, idx) == {"min_change": .3}


# ---- the acceptance protocol ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("dsh,ddd,want", [
    (0.0201, -0.01, True), (0.02, -0.01, False), (0.0201, -0.0101, False), (-0.05, 0.0101, True), (-0.0501, 0.02, False),
    (0.0, 0.01, False), (0.05, 0.02, True), (-0.01, -0.02, False)])
def test_improves_at_the_registered_edges(dsh, ddd, want):
    assert bool(C.improves(dsh, ddd)) is want
    assert C.improves(np.array([dsh]), np.array([ddd]))[0] == want


def row(**kw):
    base = {"ok": True, "oos_ok": True, "pre_ok": True, "bs_p_accept": .8}
    return {**base, **kw}


def test_verdict_rejected_accepted_and_inconclusive():
    assert C.verdict(row(ok=False)) == "rejected" and C.verdict(row(oos_ok=False)) == "rejected"
    assert C.verdict(row()) == "accepted"
    assert C.verdict(row(bs_p_accept=.69)) == "inconclusive" and C.verdict(row(bs_p_accept=.70)) == "accepted"
    assert C.verdict(row(pre_ok=False)) == "inconclusive"
    assert C.verdict(row(), [row(), row()]) == "accepted"
    assert C.verdict(row(), [row(), row(ok=False)]) == "inconclusive"


def test_pick_takes_the_best_in_sample_and_its_neighbours():
    rs = [{"is_sh_ir": x, "k": i} for i, x in enumerate([.5, .9, .7, .6])]
    best, ng = C.pick(rs)
    assert best["k"] == 1 and [n["k"] for n in ng] == [0, 2]
    best, ng = C.pick(rs[:1] + [{"is_sh_ir": 1.0, "k": 9}])
    assert best["k"] == 9 and [n["k"] for n in ng] == [0]
    best, ng = C.pick([{"is_sh_ir": 2.0, "k": 0}] + rs)
    assert best["k"] == 0 and [n["k"] for n in ng] == [0]


def test_judge_deltas_and_pre_ok_without_a_long_series():
    ref = {"sh_ir": 1.0, "dd_ir": -.30, "is_sh_ir": 1.0, "is_dd_ir": -.30, "oos_sh_ir": 1.0, "oos_dd_ir": -.30}
    r = {"sh_ir": 1.03, "dd_ir": -.30, "is_sh_ir": 1.0, "is_dd_ir": -.30, "oos_sh_ir": 1.1, "oos_dd_ir": -.2}
    j = C.judge(r, ref)
    assert j["dsh"] == pytest.approx(.03) and j["ok"] and not j["is_ok"] and j["oos_ok"] and j["pre_ok"] is True
    ref |= {"pre_sh_ir": 1.0, "pre_dd_ir": -.3}
    j = C.judge(r | {"pre_sh_ir": .9, "pre_dd_ir": -.3}, ref)
    assert j["pre_dsh"] == pytest.approx(-.1) and j["pre_ok"] is False


def test_frontier_is_linear_in_the_cagr_and_clamped():
    pts = [(.2, -.2), (.1, -.1), (.1, -.1)]
    assert C.frontier_dd(pts, .15) == pytest.approx(-.15) and C.frontier_dd(pts, .3) == -.2 and C.frontier_dd(pts, 0) == -.1


def returns(n=400, seed=0, mu=0.0005):
    idx = pd.bdate_range("2020-01-01", periods=n)
    return pd.Series(np.random.default_rng(seed).normal(mu, 0.01, n), idx)


def test_bootstrap_is_deterministic_and_identical_series_never_improve():
    ix = C.boot_indices(400, paths=60)
    assert ix.shape == (60, 400) and (ix == C.boot_indices(400, paths=60)).all() and not (ix == C.boot_indices(400, paths=60, seed=1)).all()
    assert ix.min() >= 0 and ix.max() < 400
    r, rf = returns(), pd.Series(0.0, returns().index)
    same = C.paired(r, r, rf, ix)
    assert same["bs_p_accept"] == 0 and same["bs_dsh_med"] == 0 and same["bs_ddd_med"] == 0
    better = C.paired(r + 0.002, r, rf, ix)
    assert better["bs_p_accept"] > .9 and better["bs_p_sh"] > .9 and better["bs_dsh_med"] > 0
    with pytest.raises(ValueError, match="sessions in common"):
        C.paired(r.iloc[:300], r, rf, ix)


def test_path_stats_match_a_direct_computation():
    r = returns(100).to_numpy()
    rf = np.full(100, 0.0001)
    ix = C.boot_indices(100, paths=3)
    sh, dd = C.path_stats(r, rf, ix, chunk=2)
    x = r[ix[2]] - rf[ix[2]]
    eq = np.cumprod(1 + r[ix[2]])
    assert sh[2] == pytest.approx(x.mean() / x.std(ddof=1) * np.sqrt(252))
    assert dd[2] == pytest.approx((eq / np.maximum.accumulate(eq) - 1).min())


def test_walk_forward_holds_the_past_best_for_two_years():
    idx = pd.bdate_range("2011-01-03", "2019-12-31")
    rng = np.random.default_rng(0)
    good, bad = pd.Series(rng.normal(.001, .01, len(idx)), idx), pd.Series(rng.normal(-.001, .01, len(idx)), idx)
    wf = C.walk_forward({"good": good, "bad": bad}, bad, pd.Series(0.0, idx))
    assert wf["wf_picks"].split()[0] == "2015:good" and wf["wf_dsh"] > 0 and wf["wf_ddd"] > 0
    assert len(wf["wf_picks"].split()) == 3                              # 2015, 2017, 2019


def synthetic_rows():
    """Judged rows keyed as the registered named configurations, with hand-set metrics."""
    out = []
    for key in (c.key for c in C.configs()):
        fam, grp, par, v = key.split("|")
        out.append({"key": key, "family": fam, "group": grp, "param": par, "version": v, "sh_ir": 1.0, "dd_ir": -.30,
                    "long_sh_ir": .8, "long_dd_ir": -.6, "cagr_ir": .3, "long_cagr_ir": .3, "q_bear22": -.04,
                    **{f"era_{t}_sh_ir": .7 for t in C.ERAS}})
    return out


def with_(rows_, name, **kw):
    for r in rows_:
        if r["key"] == C.NAMED[name]:
            r |= kw
    return rows_


def test_verdicts_follow_the_registered_bars_one_by_one():
    R = synthetic_rows()
    with_(R, "CONST", sh_ir=.7, dd_ir=-.6, long_sh_ir=.4, long_dd_ir=-.9)
    for r in R:                                                          # the leverage dial: flat Sharpe, deeper with lambda
        if r["group"] == "remap":
            r["dd_ir"] = -.2 - .1 * float(r["param"])
        if r["group"] == "without":
            r["sh_ir"] = 1.0 - (.12 if r["param"] == "R2" else .01)
    with_(R, "M4U_ZROZ", sh_ir=1.04, long_sh_ir=.85)
    with_(R, "M4UX", sh_ir=1.05, long_sh_ir=.84, cagr_ir=.34, long_cagr_ir=.33, q_bear22=-.04)
    with_(R, "NOHEDGE", cagr_ir=.333, long_cagr_ir=.329, q_bear22=-.11)
    pert, syn = {"share_ge": .1, "median_delta": -.02}, {"p_m4ux_gt_m4x": .6}
    cands = [{"key": "x", "verdict": "inconclusive", "version": "l", "family": "F1"}]
    V = C.verdicts(R, cands, 4, pert, syn)
    assert {k: v["pass"] for k, v in V.items()} == {f"H{i}": True for i in range(1, 12)}
    # each bar flips with the number it reads
    assert not C.verdicts(R, [{**cands[0], "verdict": "accepted"}], 4, pert, syn)["H2"]["pass"]
    assert C.verdicts(R, [{**cands[0], "verdict": "accepted", "family": "F8"}], 4, pert, syn)["H2"]["pass"]
    assert not C.verdicts(R, cands, 5, pert, syn)["H9"]["pass"]
    assert not C.verdicts(R, cands, 4, {**pert, "share_ge": .26}, syn)["H10"]["pass"]
    assert not C.verdicts(R, cands, 4, {**pert, "median_delta": .0}, syn)["H10"]["pass"]
    assert not C.verdicts(R, cands, 4, pert, {"p_m4ux_gt_m4x": .49})["H11"]["pass"]
    with_(R, "CONST", long_dd_ir=-.5)
    assert not C.verdicts(R, cands, 4, pert, syn)["H1"]["pass"]
    with_(R, "CONST", long_dd_ir=-.9)
    with_(R, "M4U_ZROZ", **{"era_2000-10_sh_ir": .67})
    assert not C.verdicts(R, cands, 4, pert, syn)["H6"]["pass"]
    with_(R, "M4U_ZROZ", **{"era_2000-10_sh_ir": .7})
    with_(R, "NOHEDGE", q_bear22=-.08)
    assert not C.verdicts(R, cands, 4, pert, syn)["H8"]["pass"]
    with_(R, "NOHEDGE", q_bear22=-.11)
    with_(R, "M4UX", dd_ir=-.35)
    assert not C.verdicts(R, cands, 4, pert, syn)["H7"]["pass"]
    for r in R:
        if r["group"] == "remap" and r["param"] == "0.5":
            r["sh_ir"] = 1.1
    assert not C.verdicts(R, cands, 4, pert, syn)["H3"]["pass"]


def test_classify_judges_against_the_version_reference_and_marks_a_risk_choice():
    n = 1800
    idx = pd.bdate_range("2011-02-23", periods=n)           # the walk-forward starts in 2015
    rng = np.random.default_rng(0)
    base = pd.Series(rng.normal(.0008, .01, n), idx)
    rf = pd.Series(0.0, idx)
    ix = C.boot_indices(n, paths=40)
    keys, rets, rws = [], {}, []
    for cfg in C.configs():
        keys.append(cfg.key)
        r = base * (1.0 if cfg.version == "l" else .5)
        if cfg.key == "F2|remap|0.5|l":
            r = base * .8 + 0.0005
        rets[cfg.key] = r
        eq = (1 + r).cumprod()
        rws.append({"key": cfg.key, "family": cfg.family, "group": cfg.group, "param": str(cfg.param), "version": cfg.version,
                    "parametric": cfg.parametric, "sh_ir": C.sharpe(r), "dd_ir": float((eq / eq.cummax() - 1).min()),
                    "is_sh_ir": C.sharpe(r.iloc[:900]), "is_dd_ir": 0.0, "oos_sh_ir": C.sharpe(r.iloc[900:]),
                    "oos_dd_ir": 0.0, "cagr_ir": float(eq.iloc[-1] - 1), "exposure": 1.0 if cfg.key != "F2|remap|0.5|l" else .5})
    out, cands = C.classify(rws, rets, rf, ix)
    by = {r["key"]: r for r in out}
    assert by[C.REF["l"]]["dsh"] == 0 and by[C.REF["l"]]["bs_p_accept"] == 0 and not by[C.REF["l"]]["ok"]
    assert by["F1|inv_vol|63|u"]["dsh"] == pytest.approx(by["F1|inv_vol|63|u"]["sh_ir"] - by[C.REF["u"]]["sh_ir"])
    assert len(out) == 242
    f1 = [c for c in cands if c["family"] == "F1" and c["version"] == "l"]
    assert sorted(c["group"] for c in f1) == ["erc", "inv_maxdd_expanding", "inv_maxdd_window", "inv_vol"]   # one pick per grid
    one = [c for c in cands if c["group"] == "inv_vol" and c["version"] == "l"]
    assert len(one) == 1 and "wf_dsh" in one[0] and "/" in one[0]["neighbors_ok"]
    assert all(c["verdict"] in ("rejected", "accepted", "inconclusive", "risk choice") for c in cands)


def test_a_tree_is_zero_before_its_first_ready_session():
    idx = pd.bdate_range("2024-01-01", periods=30)
    Cl = pd.DataFrame({"A": np.linspace(100, 130, 30), "B": 100.0, "C": 100.0}, idx)
    tree = {"step": "root", "rebalance": "daily", "children": [{"step": "if", "children": [
        {"step": "if-child", "lhs-fn": "moving-average-price", "lhs-val": "A", "lhs-fn-params": {"window": 5}, "comparator": "gt",
         "rhs-fixed-value?": True, "rhs-val": 0, "children": [{"step": "asset", "ticker": "B"}]},
        {"step": "if-child", "is-else-condition?": True, "children": [{"step": "asset", "ticker": "C"}]}]}]}
    w, ready = C.rule_weights({"R1": tree}, Cl)
    assert ready["R1"] == idx[4]                                        # the 5-day average exists from the 5th session
    assert (w["R1"].iloc[:4] == 0).all().all() and w["R1"].iloc[4]["B"] == 1.0
    P = C.make_panel(Cl.assign(QQQ=1.0, SPY=1.0, BIL=1.0, SHY=1.0, IEF=1.0), Cl.assign(QQQ=1.0, SPY=1.0, BIL=1.0, SHY=1.0, IEF=1.0),
                     pd.Series(0.0, idx), {"R1": tree}, idx[0], idx[-1])
    assert P.ready == ready and P.rf.eq(0).all()
