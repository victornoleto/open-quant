"""Rules of portfolio/004 on synthetic data: weight paths, the contribution arithmetic, the splice and the haircut, the D+1 shift, the lens and the verdicts."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core as C  # noqa: E402

TERMINAL = {"RSST": 0.27, "RSBT": 0.16, "ZROZ": 0.07, "SPY": 0.35, "CASHX": 0.15}


def months(n: int, start: str = "1970-01-31") -> pd.DatetimeIndex:
    return pd.date_range(start, periods=n, freq="ME")


# ---- weights ---------------------------------------------------------------------------------------------

def test_ramp_is_monotone_sums_to_one_and_reaches_the_target_at_its_end():
    w, keys = C.ramp(12, 24, {"SPY": 1.0}, TERMINAL)
    spy = w[:, keys.index("SPY")]
    assert np.allclose(w.sum(axis=1), 1.0)
    assert spy[0] == spy[11] == 1.0
    assert spy[11] > spy[17] > spy[24]
    assert np.allclose(w[24], [TERMINAL.get(k, 0.0) for k in keys])
    assert np.allclose(w[-1], w[24])


def test_flat_and_never_calendars():
    flat, keys = C.ramp(*C.CALENDARS["flat"], {"SPY": 1.0}, TERMINAL)
    assert np.allclose(flat[0], [TERMINAL.get(k, 0.0) for k in keys])         # the stack is on from the first month
    never, keys = C.ramp(*C.CALENDARS["never"], {"SPY": 1.0}, TERMINAL)
    assert (never[:, keys.index("SPY")] == 1.0).all()


def test_ramp_rejects_mixes_that_do_not_sum_to_one():
    with pytest.raises(ValueError, match="sums to 0.9000"):
        C.ramp(0, 10, {"SPY": 0.9}, TERMINAL)


def test_every_variant_sums_to_one_every_month_and_partial_is_15_85_until_month_143():
    specs = C.variants()
    assert len(specs) == len(C.SPECS)
    for name, (w, keys) in specs.items():
        assert w.shape == (360, len(keys)), name
        assert np.allclose(w.sum(axis=1), 1.0), name
    w, keys = specs["partial_yr1"]
    assert np.allclose(w[0], [{"RSST": 0.15, "SPY": 0.85}.get(k, 0.0) for k in keys])
    assert np.allclose(w[143], w[0]) and not np.allclose(w[145], w[0])
    assert np.allclose(w[312], [TERMINAL.get(k, 0.0) for k in keys])
    w, keys = specs["late_yr13_decayMF"]
    assert "RSST_DECAY" in keys and "RSST" not in keys
    assert "VT" in specs["early_yr1_global"][1] and "SPY" not in specs["early_yr1_global"][1]


def test_tagged_moves_only_the_stack_funds():
    assert C.tagged(TERMINAL, "RAW") == {"RSST_RAW": 0.27, "RSBT_RAW": 0.16, "ZROZ": 0.07, "SPY": 0.35, "CASHX": 0.15}
    assert C.tagged(TERMINAL, "") == TERMINAL


# ---- the contribution arithmetic -------------------------------------------------------------------------

def one_asset(rate: float, n_windows: int = 1) -> np.ndarray:
    return np.full((n_windows, 360, 1), rate)


def test_accumulate_matches_the_closed_form_with_a_constant_return_and_a_flat_cpi():
    r = 0.01
    mult, mdd, mdd10 = C.accumulate(one_asset(r), np.ones((360, 1)), np.ones((1, 360)))
    expected = sum((1 + r) ** k for k in range(1, 361)) / 360
    assert mult[0] == pytest.approx(expected)
    assert mdd[0] == 0 and mdd10[0] == 0


def test_real_contribution_beats_the_legacy_nominal_unit_when_prices_rise():
    defl = (1.003 ** np.arange(360))[None, :]
    real, *_ = C.accumulate(one_asset(0.01), np.ones((360, 1)), defl, real=True)
    legacy, *_ = C.accumulate(one_asset(0.01), np.ones((360, 1)), defl, real=False)
    assert real[0] > legacy[0]
    flat, *_ = C.accumulate(one_asset(0.01), np.ones((360, 1)), np.ones((1, 360)), real=False)
    assert flat[0] > legacy[0]                                               # inflation also eats the legacy's real wealth


def test_real_mode_is_the_same_as_a_nominal_unit_in_a_world_without_inflation():
    defl = np.ones((2, 360))
    r = np.random.default_rng(1).normal(0.005, 0.04, (2, 360, 1))
    a = C.accumulate(r, np.ones((360, 1)), defl, real=True)
    b = C.accumulate(r, np.ones((360, 1)), defl, real=False)
    assert all(np.allclose(x, y) for x, y in zip(a, b))


def test_a_drawdown_is_measured_on_real_wealth_and_the_last_ten_years_see_only_their_own_trough():
    r = one_asset(0.0)
    r[0, 10, 0] = -0.5                                                         # an early crash
    _, mdd, mdd10 = C.accumulate(r, np.ones((360, 1)), np.ones((1, 360)))
    assert mdd[0] < -0.3 and mdd10[0] == 0.0


def test_turnover_cost_is_zero_when_nothing_drifts_but_the_new_contribution_is_traded():
    flat = np.zeros((1, 360, 2))
    w = np.tile([0.5, 0.5], (360, 1))
    base, *_ = C.accumulate(flat, w, np.ones((1, 360)))
    paid, *_ = C.accumulate(flat, w, np.ones((1, 360)), cost=0.0005)
    assert base[0] == pytest.approx(1.0)
    # each month trades exactly the contribution: 1 unit x 5 bps, so the multiple falls by about 5 bps
    assert 0.9990 < paid[0] / base[0] < 0.9996


def test_a_drift_adds_turnover():
    r = np.zeros((1, 360, 2))
    r[0, :, 0] = 0.02
    w = np.tile([0.5, 0.5], (360, 1))
    cost = 0.001
    mult_free, *_ = C.accumulate(r, w, np.ones((1, 360)))
    mult_paid, *_ = C.accumulate(r, w, np.ones((1, 360)), cost=cost)
    assert mult_paid[0] < mult_free[0]


def test_accumulate_rejects_weights_that_do_not_sum_to_one_and_misshaped_inputs():
    with pytest.raises(ValueError, match="sum to 1"):
        C.accumulate(one_asset(0.0), np.full((360, 1), 0.9), np.ones((1, 360)))
    with pytest.raises(ValueError, match="shapes disagree"):
        C.accumulate(one_asset(0.0), np.ones((359, 1)), np.ones((1, 360)))


def test_windows_refuse_a_matrix_with_a_hole_and_a_short_one():
    frame = pd.DataFrame({"SPY": np.zeros(400)}, index=months(400))
    frame.iloc[100, 0] = np.nan
    with pytest.raises(ValueError, match="column SPY is empty on"):
        C.windows_of(frame)
    with pytest.raises(ValueError, match="do not cover one window"):
        C.windows_of(frame.iloc[:100].fillna(0.0))
    assert C.windows_of(frame.fillna(0.0)).shape == (41, 360, 1)


def test_deflators_start_at_one_and_a_missing_cpi_is_an_actionable_error():
    idx = months(361)
    cpi = pd.Series(np.arange(1, 362, dtype=float), index=idx)
    d = C.deflators(cpi, idx)
    assert d.shape == (2, 360) and (d[:, 0] == 1).all() and d[1, 1] == 3 / 2
    with pytest.raises(ValueError, match="CPI is missing for 1970-01"):
        C.deflators(cpi.iloc[1:], idx)


def test_rolling_returns_one_row_per_window_with_the_low_fidelity_mark():
    idx = months(362, "1987-11-30")
    mat = pd.DataFrame({"SPY": 0.005, "CASHX": 0.0}, index=idx)
    cpi = pd.Series(1.0, index=idx)
    specs = {"a": (np.tile([1.0, 0.0], (360, 1)), ["SPY", "CASHX"])}
    df = C.rolling(mat, cpi, specs)
    assert len(df) == 3 and list(df["low_fidelity"]) == [True, True, False]
    assert df["start"].iloc[0] == idx[0] and df["end"].iloc[0] == idx[359]
    assert {"a__mult", "a__mdd", "a__mdd10"} <= set(df)


# ---- the matrix ------------------------------------------------------------------------------------------

def test_haircut_cuts_only_before_the_cut():
    idx = months(30, "1987-01-31")
    cash = pd.Series(0.004, index=idx)
    mf = pd.Series(0.014, index=idx)
    out = C.haircut(mf, cash)
    assert np.allclose(out[idx < "1988-01-01"], 0.009) and np.allclose(out[idx >= "1988-01-01"], 0.014)


def test_kmlm_splice_uses_percent_before_and_the_fund_after_without_counting_the_cutoff_twice():
    cal = pd.bdate_range("1987-12-28", "1988-01-08")
    mom = pd.Series(1.0, index=pd.bdate_range("1987-12-24", "1988-01-08"))      # percent
    rf = pd.Series(0.5, index=mom.index)
    kmlm = pd.Series(0.07, index=pd.bdate_range("1987-12-31", "1988-01-08"))   # a return on the cutoff day too
    out = C.kmlm_spliced(mom, rf, kmlm, cal, start="1987-12-01")
    assert out["1987-12-31"] == pytest.approx(0.015)
    assert out["1988-01-04"] == pytest.approx(0.07)
    assert out.index.is_unique and len(out) == len(cal)


def test_kmlm_splice_leaves_a_day_the_proxy_lacks_empty():
    cal = pd.bdate_range("1987-12-28", "1987-12-31")
    mom = pd.Series(1.0, index=cal.delete(1))
    out = C.kmlm_spliced(mom, mom * 0, pd.Series(dtype=float, index=pd.DatetimeIndex([])), cal, start="1987-12-01")
    assert np.isnan(out.iloc[1]) and out.iloc[0] == pytest.approx(0.01)


def test_monthly_composes_days_and_keeps_an_empty_month_empty():
    idx = pd.bdate_range("1970-01-01", "1970-03-31")
    d = pd.DataFrame({"x": 0.01, "y": np.nan}, index=idx)
    d.loc[d.index.month == 3, "y"] = 0.0
    m = C.monthly(d)
    assert m["x"].iloc[0] == pytest.approx(1.01 ** (idx.month == 1).sum() - 1)
    assert m["y"].iloc[:2].isna().all() and m["y"].iloc[2] == 0.0


def test_d1_monthly_moves_the_month_boundary_one_session_later():
    idx = pd.bdate_range("1970-01-26", "1970-02-06")                          # Mon 26 Jan .. Fri 6 Feb
    d = pd.DataFrame({"x": 0.0}, index=idx)
    d.loc["1970-01-30", "x"] = 0.10                                           # last session of January
    d.loc["1970-02-02", "x"] = 0.20                                           # first session of February
    base, late = C.monthly(d), C.d1_monthly(d)
    assert base["x"].iloc[0] == pytest.approx(0.10) and base["x"].iloc[1] == pytest.approx(0.20)
    assert late["x"].iloc[0] == pytest.approx(1.1 * 1.2 - 1)                  # January keeps the return of the first February session
    assert late["x"].iloc[1] == 0.0
    assert late.index[0] == pd.Timestamp("1970-01-31")


def test_last_complete_month_drops_the_month_of_the_last_date():
    assert C.last_complete_month(pd.DatetimeIndex(["2026-11-25", "2026-11-27"])) == pd.Timestamp("2026-10-31")


def daily_frame(n_days: int = 400) -> pd.DataFrame:
    idx = pd.bdate_range("1987-06-01", periods=n_days)
    cols = ["SPY", "IEF", "ZROZ", "GLD", "CASHX", "VT", "VXUS", "UPRO", "MF_RAW", "DBMF", "KMLM"]
    d = pd.DataFrame(0.0004, index=idx, columns=cols)
    d["CASHX"] = 0.0001
    d["MF_RAW"] = 0.0006
    d["DBMF"] = np.nan
    d["KMLM"] = np.nan
    d.loc[d.index >= "1988-03-01", "DBMF"] = 0.001
    d.loc[d.index >= "1988-03-01", "KMLM"] = 0.0
    return d


def test_components_and_matrix_build_every_column_a_variant_holds():
    m = C.components(daily_frame())
    assert {"MF_RAW", "MF_BLEND_RAW", "low_fidelity"} <= set(m)
    assert m["low_fidelity"].iloc[0] and not m["low_fidelity"].iloc[-1]
    mat = C.matrix(m)
    for k in ("RSST", "RSST_RAW", "RSST_DECAY", "RSST_BLEND", "RSBT_BLEND", "RSIT", "RSSB_US", "MF_HC", "VT", "CASHX"):
        assert k in mat
    for name, (_, keys) in C.variants().items():
        assert set(keys) <= set(mat.columns), name
    # the stack is equity plus the leg minus (cash + spread); decay removes 2 points a year from the leg; raw has no haircut before 1988
    row = mat.index[0]
    assert mat.loc[row, "RSST_RAW"] == pytest.approx(m.loc[row, "SPY"] + m.loc[row, "MF_RAW"] - m.loc[row, "CASHX"] - C.SPREAD)
    assert mat.loc[row, "RSST_RAW"] > mat.loc[row, "RSST"]
    assert mat.loc[row, "RSST"] - mat.loc[row, "RSST_DECAY"] == pytest.approx(C.DECAY)
    late = mat.index[-1]
    assert mat.loc[late, "RSST"] == pytest.approx(mat.loc[late, "RSST_RAW"])                       # no haircut from 1988
    assert mat.loc[late, "RSST_BLEND"] != pytest.approx(mat.loc[late, "RSST"])                    # the fund's blend is on after DBMF starts


def test_components_name_what_is_missing():
    with pytest.raises(ValueError, match="lack"):
        C.components(daily_frame().drop(columns=["VT"]))


def test_a_bigger_spread_lowers_only_the_stacks():
    m = C.components(daily_frame())
    a, b = C.matrix(m), C.matrix(m, spread=2 * C.SPREAD)
    assert (a["RSST"] - b["RSST"]).round(12).eq(round(C.SPREAD, 12)).all()
    assert a["SPY"].equals(b["SPY"])


def test_book_returns_costs_follow_the_drift_and_the_first_month_is_free():
    mat = pd.DataFrame({"A": [0.1, 0.0, 0.0], "B": [0.0, 0.0, 0.0]}, index=months(3))
    free = C.book_returns(mat, {"A": 0.5, "B": 0.5})
    paid = C.book_returns(mat, {"A": 0.5, "B": 0.5}, cost=0.001)
    assert free.iloc[0] == pytest.approx(0.05) and paid.iloc[0] == free.iloc[0]
    assert paid.iloc[1] < free.iloc[1] and paid.iloc[2] == pytest.approx(free.iloc[2])
    with pytest.raises(ValueError, match="sums to"):
        C.book_returns(mat, {"A": 0.5})


# ---- the summaries ---------------------------------------------------------------------------------------

def test_head_to_head_and_cuts():
    starts = pd.to_datetime(["1975-01-31", "1985-01-31", "1990-01-31", "2000-01-31"])
    df = pd.DataFrame({"start": starts, "a__mult": [3.0, 2.0, 3.0, 1.0], "b__mult": [2.0, 2.5, 2.0, 1.5],
                       "a__mdd10": [-0.2, -0.2, -0.2, -0.2], "b__mdd10": [-0.3, -0.3, -0.3, -0.3]})
    h = C.head_to_head(df, "a", "b")
    assert h["windows"] == 4 and h["p_a_wins"] == 0.5 and h["median_gap"] == pytest.approx(0.25)
    assert h["median_mdd10_gap_pp"] == pytest.approx(10.0)
    c = C.cuts(df)
    assert len(c["from_1988"]) == 2 and len(c["1970s"]) == 1 and len(c["1980_87"]) == 1 and len(c["1988_96"]) == 1
    assert C.head_to_head(df.iloc[:0], "a", "b") == {"windows": 0}


def test_summarize_variants_counts_the_windows_above_the_control():
    df = pd.DataFrame({"never_stack__mult": [1.0, 2.0, 3.0, 4.0], "x__mult": [2.0, 1.0, 4.0, 5.0], "x__mdd": [-.3, -.2, -.1, -.4], "x__mdd10": [-.1] * 4,
                       "never_stack__mdd": [-.5] * 4, "never_stack__mdd10": [-.4] * 4})
    s = C.summarize_variants(df, ["x"])["x"]
    assert s["p_beats_never_stack"] == 0.75 and s["median"] == 3.0 and s["worst_mdd"] == -0.4 and s["worst"] == 1.0


def test_relative_stats_on_the_legacy_selfcheck_cases():
    r = np.array([0.05, -0.03, 0.02, -0.10, 0.07])
    same = C.relative_stats(r, r)
    assert same["terminal_ratio"] == pytest.approx(1.0) and same["relative_mdd"] > -1e-12 and same["longest_under_months"] == 0
    ahead = C.relative_stats(r + 0.01, r)
    assert ahead["terminal_ratio"] > 1 and ahead["longest_under_months"] == 0
    lag = C.relative_stats(np.array([-0.05, -0.05, -0.05, 0.40]), np.zeros(4))
    assert lag["longest_under_months"] == 3
    assert C._mdd(np.array([-0.5, 1.0])) < -0.49                                # a first-month crash has a peak


def test_lens_table_windows_and_error():
    n = 36
    bench = np.zeros(n)
    books = {"up": np.full(n, 0.01), "down": np.full(n, -0.01)}
    t = C.lens_table(books, bench, 1)
    assert t["up"]["n"] == 25 and t["up"]["hit_rate"] == 1.0 and t["down"]["hit_rate"] == 0.0
    assert t["down"]["worst_under_months"] == 12
    with pytest.raises(ValueError, match="do not cover"):
        C.lens_table(books, bench, 5)


def test_part_a_helpers():
    idx = months(60)
    cash = pd.Series(0.0, index=idx)
    gold = pd.Series(0.01, index=idx)
    assert C.excess_a_year(gold, cash, "1971-01-31") == pytest.approx((1.01 ** 12 - 1) * 100)
    with pytest.raises(ValueError, match="no month from"):
        C.excess_a_year(gold, cash, "2030-01-31")
    rng = np.random.default_rng(0)
    idx = months(660)
    spy = pd.Series(rng.normal(size=660), index=idx)
    c = C.corr36(spy, spy)
    assert c["last"] == pytest.approx(1.0) and c["share_positive_since_2022"] == 1.0
    eps = {"a": ("1980-01-01", "1980-06-30"), "b": ("2090-01-01", "2090-02-28")}
    out = C.crisis(pd.Series(-0.02, index=idx), pd.Series(0.01, index=idx), pd.Series(0.03, index=idx), eps)
    assert list(out) == ["a"] and out["a"]["spy"] < 0 < out["a"]["mf"] and out["a"]["mf_per_unit_equity_loss"] > 1
    carry = pd.Series(rng.normal(0, 1, 660), index=pd.date_range("1970-01-30", periods=660, freq="ME"))
    stats = C.carry_stats(carry, idx)
    assert stats["months"] == 660 and stats["ann_vol"] == pytest.approx(0.10, rel=0.01)
    with pytest.raises(ValueError, match="shares no month"):
        C.carry_stats(carry, months(5, "2090-01-31"))


# ---- the verdicts ----------------------------------------------------------------------------------------

def h2h(p=0.9, gap=0.4, p5=0.1, mdd=2.0):
    return {"windows": 100, "p_a_wins": p, "median_gap": gap, "p5_gap": p5, "median_mdd10_gap_pp": mdd}


def summary(**over):
    s = {"h2h": {"early_late": {"base": h2h(), "from_1988": h2h(0.9, 0.3, 0.0, 0.0)}, "early_late_decay": {"base": h2h(0.8), "from_1988": h2h(0.7)},
                 "partial_late": {"base": h2h(0.8, 0.2), "from_1988": h2h()}, "partial_late_decay": {"base": h2h(0.7), "from_1988": h2h()}},
         "variants": {"rssb_flat": {"median": 2.3, "p_beats_never_stack": 0.46}, "never_stack": {"median": 2.5, "p_beats_never_stack": 0.0}},
         "lens": {"1970+": {"30": {"accum_rsst15": {"hit_rate": 1.0, "worst_under_months": 60}, "accum_rsbt15": {"hit_rate": 0.92, "worst_under_months": 191}}}},
         "part_a": {"gold_excess_pct_a_year": {"1975+": 1.9}, "corr36": {"mean_2022_now": 0.4, "share_positive_since_2022": 0.87}},
         "gates": {"flat_terminal": {"required_passed": 2}, "partial_mix": {"required_passed": 1}}}
    for path, v in over.items():
        node = s
        *head, last = path.split(".")
        for k in head:
            node = node[k]
        node[last] = v
    return s


def test_verdicts_all_pass_on_the_legacy_like_case_and_each_bar_can_fail():
    assert all(v["pass"] for v in C.verdicts(summary()).values())
    cases = {
        "H1": {"h2h.early_late.base": h2h(0.7)}, "H2": {"h2h.early_late.from_1988": h2h(0.7, 0.3, 0.0, 0.0)},
        "H3": {"h2h.early_late_decay.from_1988": h2h(0.5)}, "H4": {"h2h.early_late.from_1988": h2h(0.9, 0.3, 0.2, 0.0)},
        "H5": {"h2h.partial_late_decay.base": h2h(0.5)}, "H6": {"h2h.partial_late.base": h2h(0.8, 0.05)},
        "H7": {"variants.rssb_flat": {"median": 2.6, "p_beats_never_stack": 0.4}}, "H8": {"lens": {"1970+": {"30": {
            "accum_rsst15": {"hit_rate": 1.0, "worst_under_months": 200}, "accum_rsbt15": {"hit_rate": 0.92, "worst_under_months": 191}}}}},
        "H9": {"part_a.gold_excess_pct_a_year": {"1975+": 3.5}}, "H10": {"gates.partial_mix": {"required_passed": 5}},
    }
    for h, over in cases.items():
        got = C.verdicts(summary(**over))
        assert not got[h]["pass"], h
        assert all(v["pass"] for k, v in got.items() if k != h), h


def test_h4_also_fails_on_a_large_drawdown_gap_and_h6_without_a_positive_early_gap():
    assert not C.verdicts(summary(**{"h2h.early_late.from_1988": h2h(0.9, 0.3, 0.0, 2.5)}))["H4"]["pass"]
    got = C.verdicts(summary(**{"h2h.early_late.base": h2h(0.9, -0.1)}))
    assert got["H6"]["pass"] is False and got["H6"]["value"]["median_gap_ratio"] is None
