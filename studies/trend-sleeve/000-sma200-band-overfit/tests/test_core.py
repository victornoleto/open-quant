"""Study trend-sleeve/000 rules on synthetic prices, offline: the vectorised grid equals a per-cell reference loop, the position never sees
the future, the grid has 76,296 cells in order, and the post's search and bootstrap helpers do what they say."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import grid as G  # noqa: E402

from oq_tools.signals.trend import ma_signal  # noqa: E402


def make_setup(seed=0, total=3000, i0=400, legs=1, delay_pad=0) -> G.Setup:
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("1990-01-02", periods=total)
    r = rng.normal(0.0004, 0.011, total)
    r[0] = 0.0
    px = 100 * np.cumprod(1 + r)
    r_on = np.clip(3 * r - 0.00008, -0.99, None)
    r_off = rng.normal(0.00012, 0.0008, total) if legs == 2 else np.full(total, 0.00012)
    rc = np.full(total, 0.00012)
    T = total - i0
    return G.Setup(idx, px, r_on[i0:], r_off[i0:], rc[i0:], i0, legs)


def naive_cell(s: G.Setup, kind, n, e, x, k, check, delay, cost=G.COST) -> tuple[np.ndarray, np.ndarray]:
    """One cell by plain loops: the single-pair signal, a confirmation loop, a read of the state on check days, the shift into a
    position and the return of each day. Shares no code with the vectorised path but `ma_signal`."""
    raw = ma_signal(pd.Series(s.px, s.idx), n, kind=kind, enter=e, exit=x).to_numpy()
    conf, cur = np.zeros(len(raw), int), 0
    for t in range(len(raw)):
        last = np.r_[np.zeros(k - 1), raw[:t + 1]][-k:]
        if last.sum() == k:
            cur = 1
        elif last.sum() == 0:
            cur = 0
        conf[t] = cur
    win = s.window
    if check == "Daily":
        reads = set(range(len(raw)))
    else:
        per = win.to_period("W" if check == "Weekly" else "M")
        ends = pd.Series(np.arange(len(win)), win).groupby(per).max().to_numpy()
        reads = set(range(s.i0 + 1)) | {s.i0 + int(j) for j in ends if j < len(win) - 1}
    held, cur = np.zeros(len(raw), int), 0
    for t in range(len(raw)):
        if t in reads:
            cur = conf[t]
        held[t] = cur
    T = s.T
    pos = np.array([held[s.i0 + t - 1 - delay] for t in range(T)])
    r = np.zeros(T)
    for t in range(T):
        g = s.r_on[t] if pos[t] else s.r_off[t]
        nxt = pos[t + 1] if t + 1 < T else pos[t]
        r[t] = (1 + g) * (1 - cost * s.legs * abs(nxt - pos[t])) - 1
    r[0] = 0.0
    if pos[1] == 1 or s.legs == 2:
        r[1] = (1 + r[1]) * (1 - cost) - 1
    return pos, r


CELLS = [("sma", 200, 0.02, 0.02, 1, "Daily"), ("ema", 125, 0.04, 0.03, 3, "Weekly"), ("sma", 100, 0.005, 0.08, 2, "Monthly"),
         ("ema", 75, 0.0, 0.0, 5, "Daily"), ("sma", 50, 0.08, 0.0, 1, "Weekly"), ("sma", 250, 0.0, 0.045, 3, "Monthly")]


@pytest.mark.parametrize("legs", [1, 2])
@pytest.mark.parametrize("delay", [1, 0, 2])
def test_one_cell_equals_the_per_cell_reference(legs, delay):
    s = make_setup(legs=legs)
    for cell in CELLS:
        want_pos, want_r = naive_cell(s, *cell, delay)
        pos, r = G.cell_run(s, *cell, delay=delay)
        np.testing.assert_array_equal(pos, want_pos)
        np.testing.assert_allclose(r, want_r, atol=1e-10)


@pytest.mark.parametrize("legs", [1, 2])
def test_the_block_matrices_equal_the_reference_for_the_cells_in_them(legs):
    s = make_setup(seed=3, legs=legs)
    G._SETUP, G._SPLIT, G._DELAY = s, str(s.window[1000].date()), 1
    for kind, n in (("sma", 100), ("ema", 125)):
        metrics, monthly = G.block((kind, n))
        for k_, (kind_, n_, e, x, k, check) in enumerate(c for c in CELLS if c[0] == kind and c[1] == n):
            ei, xi = BANDS_INDEX(e), BANDS_INDEX(x)
            ki, ci = G.KS.index(k), G.CHECKS.index(check)
            pos, r = naive_cell(s, kind_, n_, e, x, k, check, 1)
            eras = G.era_bounds(s.window, G._SPLIT)
            for era, (a, z, days) in enumerate(eras):
                want = G.era_metrics(r[a:z, None], pos[a:z, None], s.rc[a:z], days)[:, 0]
                got = metrics[era * 7:(era + 1) * 7, ei, xi, ki, ci]
                np.testing.assert_allclose(got, want, atol=1e-9, equal_nan=True)
            want_m = np.add.reduceat(np.log1p(r), G.month_starts(s.window))
            np.testing.assert_allclose(monthly[:, ei, xi, ki, ci], want_m, atol=1e-6)


def BANDS_INDEX(b: float) -> int:
    return int(round(b / 0.005))


def test_a_whole_universe_on_a_short_history():
    s = make_setup(seed=5, total=1500, i0=320)
    out = G.grid_universe(s, workers=1, split=str(s.window[600].date()))
    cells, monthly = out["cells"], out["monthly"]
    assert len(cells) == 76_296 == monthly.shape[1] and monthly.dtype == np.float32
    assert monthly.shape[0] == len(out["months"]) == len(out["cash"])
    j = G.cell_index("ema", 125, 0.04, 0.03, 3, "Weekly")
    assert tuple(cells.loc[j, ["kind", "n", "enter", "exit", "k", "check"]]) == ("ema", 125, 0.04, 0.03, 3, "Weekly")
    pos, r = G.cell_run(s, "ema", 125, 0.04, 0.03, 3, "Weekly")
    want = G.summarize(r, pos, s.rc, s.window)
    for name in G.METRICS:
        assert cells.loc[j, f"{name}_full"] == pytest.approx(want[name], abs=1e-5, nan_ok=True)
    np.testing.assert_allclose(monthly[:, j], np.add.reduceat(np.log1p(r), G.month_starts(s.window)), atol=1e-5)


def test_the_grid_has_76296_cells_per_universe_in_order():
    t = G.cells_table()
    assert len(t) == 76_296 and 10 * len(t) == 762_960
    assert t.iloc[0].tolist() == ["sma", 50, 0.0, 0.0, 1, "Daily"]
    assert t.iloc[-1].tolist() == ["ema", 300, 0.08, 0.08, 5, "Monthly"]
    assert G.cell_index("sma", 200, 0.04, 0.03, 1, "Daily") == t.index[(t.kind == "sma") & (t.n == 200) & np.isclose(t.enter, 0.04) & np.isclose(t.exit, 0.03) & (t.k == 1) & (t.check == "Daily")][0]
    with pytest.raises(ValueError, match="0.5% steps"):
        G.cell_index("sma", 200, 0.0123, 0.0, 1, "Daily")


# ---- the position never sees the future ----------------------------------------------------------

def test_a_price_change_does_not_move_a_position_before_two_sessions_later():
    s = make_setup(seed=7)
    pos0, _ = G.plane_run(s, [0.0, 0.02], [0.0, 0.03])
    p = s.i0 + 900
    px = s.px.copy()
    px[p] *= 1.5
    s2 = G.Setup(s.idx, px, s.r_on, s.r_off, s.rc, s.i0, s.legs)
    pos1, _ = G.plane_run(s2, [0.0, 0.02], [0.0, 0.03])
    first = p - s.i0 + 2                      # signal at the close of p, trade at p + 1, earns from p + 2
    np.testing.assert_array_equal(pos0[:first], pos1[:first])
    assert (pos0[first:] != pos1[first:]).any()


def test_truncating_the_series_does_not_change_the_past():
    s = make_setup(seed=8)
    cut = 2200
    t = G.Setup(s.idx[:cut], s.px[:cut], s.r_on[:cut - s.i0], s.r_off[:cut - s.i0], s.rc[:cut - s.i0], s.i0, s.legs)
    for check in ("Daily", "Monthly"):
        a, _ = G.cell_run(s, "sma", 100, 0.02, 0.03, 2, check)
        b, _ = G.cell_run(t, "sma", 100, 0.02, 0.03, 2, check)
        # the last month read of the cut series is not final, so compare up to a session before the end of its last month
        np.testing.assert_array_equal(a[:cut - s.i0 - 25], b[:cut - s.i0 - 25])


def test_a_window_that_starts_too_early_is_refused():
    s = make_setup(i0=1)
    with pytest.raises(ValueError, match="sessions before it"):
        s.source_rows("Daily", 1)


# ---- metrics by hand -------------------------------------------------------------------------------

def test_era_metrics_by_hand():
    r = np.array([[0.10], [-0.20], [0.10], [0.0]])
    pos = np.array([[1], [1], [0], [0]])
    rc = np.zeros(4)
    m = dict(zip(G.METRICS, G.era_metrics(r, pos, rc, 365.25 * 2)[:, 0]))
    lg = np.log1p([0.10, -0.20, 0.10, 0.0])
    assert m["G"] == pytest.approx(lg.mean() * 252)
    assert m["MDD"] == pytest.approx(np.expm1(np.log1p(-0.2)), rel=1e-12)       # the one losing day from a new high: 0.88 / 1.1 - 1
    assert m["CAGR"] == pytest.approx((1.1 * 0.8 * 1.1) ** 0.5 - 1)
    assert m["TPY"] == pytest.approx(0.5) and m["ON"] == 0.5


def test_a_flat_column_has_zero_sharpe_and_no_calmar():
    m = dict(zip(G.METRICS, G.era_metrics(np.zeros((5, 1)), np.zeros((5, 1), int), np.zeros(5), 365.25)[:, 0]))
    assert m["S"] == 0.0 and np.isnan(m["Calmar"]) and m["MDD"] == 0.0


# ---- neighbourhood, region, medoid -----------------------------------------------------------------

import overfit as O  # noqa: E402
import reddit as R  # noqa: E402
import synthetic as S  # noqa: E402


def test_neighbourhood_by_hand_and_at_the_edges():
    x = np.zeros(G.SHAPE)
    x[0, 5, 5, 5, 0, 0] = 27.0                      # one cell in the middle: its 27 neighbours (itself included) each see it
    nb = O.neighborhood(x)
    assert nb[0, 5, 5, 5, 0, 0] == pytest.approx(1.0) and nb[0, 6, 6, 4, 0, 0] == pytest.approx(1.0) and nb[0, 7, 5, 5, 0, 0] == 0.0
    corner = np.zeros(G.SHAPE)
    corner[0, 0, 0, 0, 0, 0] = 8.0                  # a corner has 8 cells in its cube
    assert O.neighborhood(corner)[0, 0, 0, 0, 0, 0] == pytest.approx(1.0)
    assert O.neighborhood(corner)[0, 1, 1, 1, 0, 0] == pytest.approx(8 / 27)
    assert O.neighborhood(corner)[1, 0, 0, 0, 0, 0] == 0.0     # the other average never mixes


def test_smoothness_flags_an_isolated_peak():
    rng = np.random.default_rng(0)
    x = rng.normal(0, 0.001, G.SHAPE)
    x[0, 5, 8, 8, 1, 1] += 0.5
    sm = O.smoothness(x)
    assert sm[0, 5, 8, 8, 1, 1] > 0.4
    cells = G.cells_table()
    for m in ("G", "S"):
        for era in G.ERAS:
            cells[f"{m}_{era}"] = x.ravel()
    sc = O.scores(cells)
    assert sc["peakG"].sum() >= 1 and sc.loc[G.cell_index("sma", 175, 0.04, 0.04, 2, "Weekly"), "peakG"]


def test_spearman_and_percentile():
    assert O.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert O.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert O.pct_rank([5, 1, 3]).tolist() == [1.0, pytest.approx(1 / 3), pytest.approx(2 / 3)]


def test_region_needs_the_top_quartile_everywhere_and_relaxes_when_empty():
    rng = np.random.default_rng(1)
    sc = {}
    for u in ("U1", "U3"):
        sc[u] = pd.DataFrame({f"nb{m}_{e}": rng.normal(size=G.N_CELLS) for m in ("G", "S") for e in ("e1", "e2")})
    mask, tag = O.region_with_relaxing(sc)
    assert tag != "empty" and mask.sum() < 0.25 * G.N_CELLS
    top = np.arange(G.N_CELLS) < 40                  # forty cells are best in all eight scores
    for u in sc:
        for c in sc[u]:
            sc[u][c] = np.where(top, 10.0, sc[u][c])
    mask, tag = O.region_with_relaxing(sc)
    assert tag == "top quartile" and mask[:40].all() and mask.sum() >= 40


def test_medoid_is_the_most_central_cell_and_ties_go_to_fewer_switches():
    cells = G.cells_table()
    cells["TPY_full"] = 5.0
    mask = np.zeros(len(cells), bool)
    inside = [G.cell_index("sma", n, e, 0.02, 1, "Daily") for n in (150, 200, 250) for e in (0.0, 0.02, 0.04)]
    mask[inside] = True
    assert O.medoid(cells, mask) == G.cell_index("sma", 200, 0.02, 0.02, 1, "Daily")
    two = [G.cell_index("sma", 200, 0.0, 0.0, 1, "Daily"), G.cell_index("sma", 200, 0.0, 0.0, 1, "Weekly")]
    mask = np.zeros(len(cells), bool)
    mask[two] = True
    cells.loc[two[1], "TPY_full"] = 1.0
    assert O.medoid(cells, mask) == two[1]


# ---- PBO, N effective, RC / SPA, DSR ------------------------------------------------------------------

def planted(months=360, n=60, seed=0, edge_col=7, edge=0.02):
    rng = np.random.default_rng(seed)
    x = rng.normal(0.005, 0.03, (months, n))
    x[:, edge_col] += edge
    return x.astype(np.float32), np.full(months, 0.003)


def test_pbo_block_sees_a_planted_edge_and_reports_what_survives():
    x, cash = planted()
    out = O.pbo_block(O.excess_matrix(x, cash), 8)
    assert out["G"]["pbo"] < 0.1 and out["S"]["pbo"] < 0.1 and out["G"]["n_combinations"] == 70
    assert 0.3 < out["G"]["kept"] < 1.6 and sum(out["G"]["logit_hist"]["counts"]) == 70


def test_sampled_columns_are_reproducible_and_keep_the_anchors():
    a = O.sample_columns(1000, 50, 0, always=[3, 999])
    assert a.tolist() == O.sample_columns(1000, 50, 0, always=[3, 999]).tolist() and {3, 999} <= set(a) and len(a) in (51, 52)


def test_n_effective_is_one_for_copies_and_n_for_independent_columns():
    rng = np.random.default_rng(2)
    base = rng.normal(size=(500, 1))
    assert O.n_effective(np.repeat(base, 5, axis=1) + 1e-9 * rng.normal(size=(500, 5)), np.arange(5)) == pytest.approx(1.0, abs=1e-3)
    assert O.n_effective(rng.normal(size=(5000, 6)), np.arange(6)) == pytest.approx(6.0, rel=0.1)
    shared = base + 0.1 * rng.normal(size=(500, 4))
    assert O.n_effective(shared, np.arange(4), against=base[:, 0]) > 3.0      # without the common part they are nearly independent


def test_rc_spa_finds_planted_timing_and_not_noise():
    x, cash = planted(months=480, n=40, edge=0.01)
    bench = np.asarray(x[:, 0], dtype=float)
    hit = O.rc_spa(x, cash, bench, resamples=200, block_mean=12, seed=0)
    assert hit["G"]["rc_p"] < 0.05 and hit["G"]["k_best"] == 7
    rng = np.random.default_rng(4)
    noise = rng.normal(0.005, 0.03, (480, 40)).astype(np.float32)
    flat = O.rc_spa(noise, cash, np.asarray(noise[:, 0], dtype=float), resamples=200, block_mean=12, seed=0)
    assert flat["G"]["rc_p"] > 0.05 and flat["S"]["spa_p"] > 0.05


def test_deflation_penalises_more_trials():
    rng = np.random.default_rng(5)
    r = rng.normal(0.0008, 0.01, 2500)
    sharpes = rng.normal(0.02, 0.03, 500)
    out = O.deflated(r, sharpes, {"few": 10, "many": 700_000})
    assert out["many"]["p_value"] >= out["few"]["p_value"] and out["many"]["sr0_annual"] > out["few"]["sr0_annual"]
    assert out["few"]["haircut"]["adjusted_sharpe"] >= out["many"]["haircut"]["adjusted_sharpe"]
    assert O.deflated(-np.abs(r), sharpes, {"n": 10})["n"]["haircut"] is None


# ---- walk-forward and stability ---------------------------------------------------------------------

def tiny_grid(months=480, seed=0):
    """A monthly matrix for the whole grid built from 12 independent paths: cell i is path i % 12, so every pick is checkable."""
    rng = np.random.default_rng(seed)
    paths = rng.normal(0.004, 0.03, (months, 12))
    return paths[:, np.arange(G.N_CELLS) % 12].astype(np.float32), np.full(months, 0.002)


def test_walk_forward_uses_only_the_past():
    x, cash = tiny_grid()
    months = pd.date_range("1980-01-31", periods=len(x), freq="ME")
    fixed = {"SMA200 0/0": 0, "SMA200 +-2%": 1, "+4/-3": 2}
    base = O.walk_forward(x, cash, months, fixed, 1990)
    y = x.copy()
    y[months.year >= 2005] = np.random.default_rng(9).normal(0.1, 0.01, ((months.year >= 2005).sum(), G.N_CELLS)).astype(np.float32)
    changed = O.walk_forward(y, cash, months, fixed, 1990)
    n_before = int(((months.year >= 1990) & (months.year < 2005)).sum() / 12)
    for r in base["rules"]:
        assert base["rules"][r]["picks"][:n_before + 1] == changed["rules"][r]["picks"][:n_before + 1]    # the pick of 2005 sees up to 2004
    assert set(base["rules"]) == {"argmax_G", "argmax_S", "argmax_nb_G", "argmax_nb_S"} and base["first_test_year"] == 1990
    assert base["rules"]["argmax_G"]["years"] == 2019 - 1990 + 1


def test_stability_counts_distinct_argmax_cells_and_regions():
    x, cash = tiny_grid(months=300, seed=3)
    cells = G.cells_table()
    out = O.stability(x, cash, cells, np.zeros(G.N_CELLS, bool), horizons=(10,))
    g = out["10y"]["G"]
    assert g["windows"] == 300 - 120 + 1 and 1 <= g["distinct_cells"] <= g["windows"] and g["share_in_region"] == 0.0
    assert 0 <= g["monthly_jumps"] <= 1 and set(out["10y"]) == {"G", "G_nb", "S", "S_nb"}


# ---- the Reddit rule, the author's search, V-DCA ------------------------------------------------------

def test_vdca_buys_qqq_a_twelfth_a_month_end_after_the_sale():
    window = pd.bdate_range("2020-01-02", periods=420)
    pos = np.ones(len(window), int)
    pos[60:] = 0                                      # sold on day 60
    w_on, w_q = R.vdca_weights(pos, window)
    assert (w_on[:60] == 1).all() and (w_on[60:] == 0).all() and (w_q[:60] == 0).all()
    month_ends = [i for i in range(60, len(window) - 1) if window[i].month != window[i + 1].month]
    assert w_q[60] == 0.0
    for m, i in enumerate(month_ends[:14], start=1):
        assert w_q[i + 1] == pytest.approx(min(1.0, m / 12))     # the day after the m-th month end: m / 12 in QQQ
    assert w_q.max() == 1.0


def test_vdca_costs_every_purchase_and_matches_a_plain_exit_before_the_first_month_end():
    s = make_setup(seed=11, total=1500, i0=330)
    pos, r_plain = G.cell_run(s, *R.RULE)
    rq = np.full(s.T, 0.0003)
    r = R.vdca_returns(s, rq, pos)
    assert len(r) == s.T and r[0] == 0.0 and np.isfinite(r).all()
    assert np.isclose(r, r_plain, atol=0.2).all()            # a different exit, the same rule: close, not equal


def test_author_search_ranks_the_25_cells_by_final_wealth():
    assert len(R.AUTHOR) == 25 and (0.04, 0.03) in R.AUTHOR and (0.0, 0.0) in R.AUTHOR and (0.05, 0.05) in R.AUTHOR
    s = make_setup(seed=12, total=2500, i0=600)
    frame = pd.DataFrame({"SPYSIM": s.px, "TQQQSIM": np.cumprod(1 + np.r_[np.zeros(s.i0), s.r_on]), "QQQSIM": 100 * np.cumprod(1 + np.r_[np.zeros(s.i0), s.r_off]),
                          "CASHX": np.cumprod(1 + np.r_[np.zeros(s.i0), s.rc])}, s.idx)
    out = R.author_search(frame, s.window[0], s.window[-1], 1)
    assert out["of"] == 25 and 1 <= out["rank_4_3"] <= 25 and out["winner"] in out["final_by_cell"]
    ranked = sorted(out["final_by_cell"], key=out["final_by_cell"].get, reverse=True)
    assert ranked[0] == out["winner"] and ranked.index("4/3") + 1 == out["rank_4_3"]
    assert R.buy_hold(frame, "TQQQSIM", s.window[0], s.window[-1])["mdd"] <= 0


# ---- the synthetic histories -------------------------------------------------------------------------

def test_circular_blocks_are_runs_of_252_rows_that_wrap():
    take = S.circular_blocks(1000, 700, np.random.default_rng(0))
    assert len(take) == 700 and take.max() < 1000
    runs = np.diff(take[:252]) % 1000
    assert (runs == 1).all()                          # inside a block, consecutive rows (wrapping at the end)


def test_the_leveraged_fund_is_the_formula_less_its_expense():
    r = np.array([0.01, -0.02, 0.0])
    fr = np.array([0.0001, 0.0001, 0.0001])
    want = 3 * r - 1.1 * 2 * (fr + 0.4 / 100 / 252) - 0.5 * 2 / 100 / 252
    np.testing.assert_allclose(S.leveraged(r, fr), want)
    assert S.leveraged(np.array([-0.5]), np.array([0.0]))[0] == -1.0           # floored


def test_analyse_finds_the_search_beating_the_edge_in_histories_where_the_plane_is_noisy():
    cells = S.PLANE
    rng = np.random.default_rng(6)
    j = cells.index((0.04, 0.03))
    j00 = cells.index((0.0, 0.0))
    real = rng.normal(0.17, 0.003, len(cells))
    real[j] = real[j00] + 0.0035
    sim_g = rng.normal(0.17, 0.01, (300, len(cells)))
    out = S.analyse(cells, sim_g, sim_g, real, real)
    a = out["G"]["+4/-3"]
    assert a["real_edge_vs_0_0"] == pytest.approx(0.0035) and a["p_search_beats_edge"] > 0.9 and a["p_cell_is_argmax"] < 0.05 and out["histories"] == 300


def test_a_history_through_the_engine_is_reproducible_and_off_through_the_warm_up():
    rng = np.random.default_rng(1)
    rows = pd.DataFrame({"sig": rng.normal(0.0004, 0.011, 3000), "idx_on": rng.normal(0.0005, 0.014, 3000),
                         "fr": np.full(3000, 0.00015), "cash": np.full(3000, 0.00012)})
    take = S.circular_blocks(3000, 1500 + S.WARM, np.random.default_rng(7))
    a = S.case_setup(rows, take, False, 1500 + S.WARM)
    b = S.case_setup(rows, take, False, 1500 + S.WARM)
    g1, s1 = S.plane_stats(a, [(0.0, 0.0), (0.04, 0.03)])
    g2, s2 = S.plane_stats(b, [(0.0, 0.0), (0.04, 0.03)])
    np.testing.assert_array_equal(g1, g2)
    assert a.legs == 1 and S.case_setup(rows, take, True, 1500 + S.WARM).legs == 2 and a.i0 == S.WARM and np.isfinite(s1).all()


def test_the_synthetic_simulation_runs_in_a_process_pool():
    rng = np.random.default_rng(1)
    rows = pd.DataFrame({"sig": rng.normal(0.0004, 0.011, 3000), "idx_on": rng.normal(0.0005, 0.014, 3000),
                         "fr": np.full(3000, 0.00015), "cash": np.full(3000, 0.00012)})
    g1, s1 = S.simulate(rows, S.AUTHOR, False, 600, reps=4, workers=2)
    g2, _ = S.simulate(rows, S.AUTHOR, False, 600, reps=4, workers=1)
    assert g1.shape == s1.shape == (4, 25)
    np.testing.assert_allclose(g1, g2)


def test_universes_keep_their_on_and_off_keys():
    """YAML 1.1 would turn `on` and `off` into booleans."""
    assert G.UNIVERSES["U1"]["on"] == "UPROSIM" and G.UNIVERSES["U5"]["off"] == "IEFSIM" and str(G.UNIVERSES["end"]) == "2026-11-27"


# ---- sections 6 and 7 helpers ----------------------------------------------------------------------

import sectors as SE  # noqa: E402


def sector_frame(total=1500, seed=3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2001-01-02", periods=total)
    r = rng.normal(0.0004, 0.012, total)
    sig = pd.Series(100 * np.cumprod(1 + r), idx)
    on = pd.Series(100 * np.cumprod(1 + 3 * r), idx)
    sig.iloc[:20] = np.nan                                   # the signal starts 20 sessions late
    on.iloc[:60] = np.nan                                    # the fund later still: it is not the fund that sets the start
    return pd.DataFrame({"SIG": sig, "ON": on, "CASHX": 100 * np.cumprod(np.full(total, 1.00012))}, idx)


def test_first_valid_plus_counts_sessions_after_the_first_close_of_the_columns():
    f = sector_frame()
    assert SE.first_valid_plus(f, ["SIG"], 300) == f.index[320]
    assert SE.first_valid_plus(f, ["SIG", "ON"], 300) == f.index[360]


def test_last_valid_is_the_earliest_last_close_and_stop_caps_it():
    f = sector_frame()
    f.loc[f.index[-10]:, "ON"] = np.nan
    assert SE.last_valid(f, ["SIG", "ON"]) == f.index[-11]
    assert SE.last_valid(f, ["SIG"], stop=f.index[100]) == f.index[100]


def test_pair_block_starts_where_asked_and_holds_the_fund_over_the_same_days():
    f = sector_frame()
    start, end = SE.first_valid_plus(f, ["SIG"]), f.index[-1]
    b = SE.pair_block(f, "SIG", "ON", "SIG", start, end)
    assert b["span"] == [str(start.date()), str(end.date())]
    years = (end - start).days / 365.25
    held = (f["ON"].loc[end] / f["ON"].loc[start]) ** (1 / years) - 1
    assert b["held"]["cagr"] == pytest.approx(held, abs=1e-3)       # the first day's return belongs to the base day
    assert set(b) == {"span", "SMA200 0/0", "SMA200 +-2%", "+4/-3", "held", "index"}


def test_variance_ratio_is_above_one_for_trends_and_below_one_for_reversals():
    idx = pd.bdate_range("2000-01-03", periods=2400)
    m = idx.to_series().groupby([idx.year, idx.month]).ngroup().to_numpy()
    trend = np.where((m // 12) % 2 == 0, 0.02, -0.02) * 1.0     # a year up, a year down
    revert = np.where(m % 2 == 0, 0.02, -0.02) * 1.0           # a month up, a month down
    per_day = lambda x: pd.Series(100 * np.exp(np.cumsum(x / 21)), idx)  # noqa: E731
    assert SE.variance_ratio(per_day(trend)) > 1 > SE.variance_ratio(per_day(revert))
