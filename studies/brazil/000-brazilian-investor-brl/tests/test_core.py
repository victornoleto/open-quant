"""Rules of study brazil/000, offline: synthetic prices, hand-computed series, the verdicts at their bars' edges."""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

from oq_tools.core.sim import simulate  # noqa: E402
from oq_tools.tactical.core_sleeve import simulate_account  # noqa: E402


def idx(n=60, start="2020-01-01"):
    return pd.bdate_range(start, periods=n)


# ---- the dollar prices in reais ----------------------------------------------------------------------

def test_to_brl_multiplies_every_price_by_the_last_ptax_up_to_the_session():
    i = idx(5)
    op, cl = pd.DataFrame({"A": [10., 11, 12, 13, 14]}, i), pd.DataFrame({"A": [10.5, 11.5, 12.5, 13.5, 14.5]}, i)
    ptax = pd.Series([4.0, 5.0], [i[0] - pd.Timedelta(days=3), i[2]])                  # a rate before the window, then a change on the third session
    o, c = C.to_brl(op, cl, ptax)
    assert c["A"].tolist() == pytest.approx([42.0, 46.0, 62.5, 67.5, 72.5]) and o["A"].tolist() == pytest.approx([40.0, 44.0, 60.0, 65.0, 70.0])


def test_to_brl_raises_when_the_ptax_starts_after_the_first_session():
    i = idx(3)
    frame = pd.DataFrame({"A": [1., 2, 3]}, i)
    with pytest.raises(ValueError, match="PTAX has no value up to 2020-01-01"):
        C.to_brl(frame, frame, pd.Series([4.0], [i[1]]))


def test_on_sessions_forward_fills_a_brazilian_series_onto_the_american_calendar_and_raises_before_its_start():
    s = pd.Series([1.0, 2.0, 3.0], pd.to_datetime(["2020-01-02", "2020-01-06", "2020-01-08"]))
    out = C.on_sessions(s, pd.DatetimeIndex(["2020-01-03", "2020-01-06", "2020-01-07", "2020-01-09"]))
    assert out.tolist() == [1.0, 2.0, 2.0, 3.0]
    with pytest.raises(ValueError, match="no value up to 2019-12-31"):
        C.on_sessions(s, pd.DatetimeIndex(["2019-12-31"]))


# ---- the Brazilian series ----------------------------------------------------------------------------

def test_check_gaps_accepts_holidays_and_raises_on_a_hole_inside_the_window():
    s = pd.Series(1.0, pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-08", "2020-03-02", "2020-03-03"]))
    C.check_gaps(s, "CDI", "2020-01-02", "2020-01-08")                                 # gaps of 1 and 5 days
    C.check_gaps(s, "CDI", "2020-03-02", "2020-03-03")                                 # the hole before the window does not matter
    with pytest.raises(ValueError, match="CDI has a hole of 54 days ending on 2020-03-02"):
        C.check_gaps(s, "CDI", "2020-01-02", "2020-03-03")
    with pytest.raises(ValueError, match="hole of 54 days"):
        C.check_gaps(s, "CDI", "2020-01-20", "2020-03-03")                             # the last value before the window counts


def test_splice_scales_the_new_source_to_the_old_one_on_the_common_date():
    old = pd.Series([100.0, 101.0, 102.0], pd.to_datetime(["2023-05-18", "2023-05-19", "2023-05-22"]))
    new = pd.Series([2.0, 4.0, 6.0], pd.to_datetime(["2023-05-19", "2023-05-22", "2023-05-23"]))
    out = C.splice(old, new, "2023-05-22")
    assert out.tolist() == pytest.approx([100.0, 101.0, 102.0, 153.0]) and out.index[-1] == pd.Timestamp("2023-05-23")
    with pytest.raises(ValueError, match="no date in common on 2023-05-23"):
        C.splice(old, new, "2023-05-23")


def test_cdi_index_compounds_the_daily_percentage_and_the_daily_return_is_its_change():
    r = pd.Series([0.05, 0.10, 0.05], pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06"]))
    cdi = C.cdi_index(r)
    assert cdi.tolist() == pytest.approx([1.0005, 1.0005 * 1.001, 1.0005 * 1.001 * 1.0005])
    assert C.daily_return(cdi, pd.DatetimeIndex(["2020-01-02", "2020-01-03", "2020-01-04", "2020-01-06"])).tolist() == pytest.approx([0.0, 0.001, 0.0, 0.0005])


def test_ipca_index_dates_each_month_on_the_first_day_of_the_next_one():
    m = pd.Series([1.0, 2.0], pd.to_datetime(["2020-01-01", "2020-02-01"]))
    ip = C.ipca_index(m)
    assert ip.index.tolist() == [pd.Timestamp("2020-02-01"), pd.Timestamp("2020-03-01")] and ip.tolist() == pytest.approx([1.01, 1.01 * 1.02])


def test_irr_real_takes_the_inflation_of_the_window_annualised():
    ip = pd.Series([1.0, 1.1], [pd.Timestamp("2020-01-01"), pd.Timestamp("2022-01-01")])
    infl = 1.1 ** (365.25 / 731) - 1
    assert C.irr_real(0.20, ip, "2020-01-01", "2022-01-01") == pytest.approx(1.2 / (1 + infl) - 1)


def test_with_fee_takes_the_fee_a_session_off_the_index_return():
    s = pd.Series([100.0, 101.0, 102.01], idx(3))
    out = C.with_fee(s, 0.0252)                                                        # 0.0252 / 252 = 1e-4 a day
    assert out.tolist() == pytest.approx([100.0, 100.0 * (1 + 0.01 - 1e-4), 100.0 * (1 + 0.01 - 1e-4) * (1 + 0.01 - 1e-4)])


# ---- the account in reais ----------------------------------------------------------------------------

def frames(n=300, seed=1):
    i = idx(n)
    rng = np.random.default_rng(seed)
    px = {t: 100 * np.cumprod(1 + rng.normal(0.0004, 0.012, n)) for t in C.SLEEVE}
    cl = pd.DataFrame(px, i).assign(QQQ=100.0, SPY=100.0, IEF=100.0)
    funds = pd.DataFrame({"GDE": 100 * np.cumprod(1 + rng.normal(0.0004, 0.008, n)), "RSST": 100 * np.cumprod(1 + rng.normal(0.0004, 0.008, n))}, i)
    ptax = pd.Series(4 + np.cumsum(rng.normal(0, 0.03, n)), i)
    br = pd.DataFrame({"IMA-B": 1000 * np.cumprod(1 + np.full(n, 0.0004)), "IMA-B 5": 1000 * np.cumprod(1 + np.full(n, 0.0003)), "CDI": 1000 * np.cumprod(1 + np.full(n, 0.0002))}, i)
    return cl, cl[C.SLEEVE] * 1.002, funds, ptax, br


def test_account_prices_are_dollar_columns_times_the_ptax_and_brazilian_columns_as_they_are_at_the_close():
    cl, op, funds, ptax, br = frames(20)
    o, c = C.account_prices(cl, op, funds, ptax, br)
    assert set(c.columns) == {*C.SLEEVE, "QQQ", "SPY", "IEF", "GDE", "RSST", "IMA-B", "IMA-B 5", "CDI"} and list(o.columns) == list(c.columns)
    assert c["GDE"].tolist() == pytest.approx((funds["GDE"] * ptax).tolist()) and c["IMA-B 5"].tolist() == pytest.approx(br["IMA-B 5"].tolist())
    assert o["TQQQ"].tolist() == pytest.approx((op["TQQQ"] * ptax).tolist()) and (o["GDE"] == c["GDE"]).all() and (o["CDI"] == c["CDI"]).all() and (o["QQQ"] == c["QQQ"]).all()


def test_tax_in_reais_on_converted_prices_equals_the_simulators_fx_rule():
    """The identity of H-less rule D1 in miniature: dollar prices with `fx=ptax` and the same prices already in reais (initial scaled by the first rate) pay the same tax."""
    cl, op, funds, ptax, _ = frames(400)
    W = pd.DataFrame(0.0, cl.index, ["TQQQ", "PSQ"])
    W["TQQQ"] = np.where(np.arange(len(W)) % 80 < 40, 1.0, 0.0)
    W["PSQ"] = 1.0 - W["TQQQ"]
    a = simulate(W, op[["TQQQ", "PSQ"]], cl[["TQQQ", "PSQ"]], fx=ptax, tax_rate=0.15, cost=0.0, exec="close")
    o, c = C.to_brl(op[["TQQQ", "PSQ"]], cl[["TQQQ", "PSQ"]], ptax)
    b = simulate(W, o, c, tax_rate=0.15, cost=0.0, exec="close", initial=10_000.0 * ptax.iloc[0])
    gap = C.identity_gaps(a, b, ptax)
    assert gap["tax_realized"] < 1e-9 and gap["equity_final"] < 1e-9 and a.net.taxes["realized"].abs().sum() > 0


def test_identity_gaps_see_a_difference():
    cl, op, funds, ptax, _ = frames(200)
    W = pd.DataFrame({"TQQQ": 1.0}, cl.index)
    a = simulate(W, op[["TQQQ"]], cl[["TQQQ"]], fx=ptax, tax_rate=0.15, exec="close")
    o, c = C.to_brl(op[["TQQQ"]], cl[["TQQQ"]], ptax)
    b = simulate(W, o, c * np.linspace(1.0, 1.05, len(c))[:, None], tax_rate=0.15, exec="close", initial=10_000.0 * ptax.iloc[0])
    assert C.identity_gaps(a, b, ptax)["equity_final"] > 1e-3


# ---- the 62 configurations ---------------------------------------------------------------------------

def test_the_sixty_two_configurations_are_the_registered_ones_once_each():
    cfgs = C.configs()
    keys = [c.key for c in cfgs]
    assert len(cfgs) == C.META["n_trials"] == 62 and len(set(keys)) == 62
    fam = [c.family for c in cfgs]
    assert (fam.count("S"), fam.count("F"), fam.count("C"), fam.count("P002")) == (11, 20, 30, 1)
    assert keys[0] == "S|0.0" and "S|0.3" in keys and "F|IMA-B 5|0.2" in keys and "C|CDI|1.0" in keys and keys[-1] == "P002"
    assert {c.bond for c in cfgs if c.family == "F"} == {"IMA-B", "IMA-B 5", "CDI", "IEF", "ZROZ"} and {c.bond for c in cfgs if c.family == "C"} == {"IMA-B", "IMA-B 5", "CDI"}


def test_abc_splits_the_core_between_the_funds_and_the_bucket_c_and_keeps_the_sleeve_as_the_target():
    core, target = C.abc(0.5, 0.3, 0.2, "IMA-B 5")
    assert core == pytest.approx({"GDE": 0.275, "RSST": 0.225, "IMA-B 5": 0.2}) and target == 0.3
    assert C.abc(0.7, 0.3, 0.0, "IMA-B") == (pytest.approx({"GDE": 0.385, "RSST": 0.315}), 0.3)   # no bucket C: no third ticker


def test_abc_at_the_extremes_keeps_a_valid_core():
    core, target = C.abc(0.0, 1.0, 0.0, None)                                          # the sleeve alone: the usual core, never bought (target 1)
    assert core == {"GDE": 0.55, "RSST": 0.45} and target == 1.0
    core, target = C.abc(0.0, 0.0, 1.0, "CDI")                                         # all in the bucket C
    assert core == {"CDI": 1.0} and target == 0.0


def test_each_configuration_uses_the_core_band_except_the_portfolio_002_rule():
    by = {c.key: c for c in C.configs()}
    assert by["S|0.3"].core_band == 0.05 and by["F|IEF|0.4"].core_band == 0.05 and by["C|IMA-B|0.7"].core_band == 0.05 and by["P002"].core_band is None
    assert by["S|0.3"].target == 0.3 and by["F|IEF|0.4"].target == 0.3 and by["C|IMA-B|0.7"].target == pytest.approx(0.3 * 0.3)
    assert by["F|IEF|0.4"].core == pytest.approx({"GDE": 0.55 * 0.3, "RSST": 0.45 * 0.3, "IEF": 0.4})


def test_run_account_takes_the_registered_account_and_only_the_columns_it_needs():
    cl, op, funds, ptax, br = frames(300)
    prices = C.account_prices(cl, op, funds, ptax, br)
    W = pd.DataFrame(0.0, cl.index, C.SLEEVE)
    W["TQQQ"] = 1.0
    cfg = {c.key: c for c in C.configs()}["F|IMA-B 5|0.2"]
    res = C.run_account(prices, W, cl.index[0], cfg=cfg)
    assert res.net.initial == 10_000
    held = {t for t in res.net.ledger["ticker"]}
    assert {"GDE", "RSST", "IMA-B 5", "TQQQ"} <= held and "IEF" not in held
    # a column that is NaN where the account does not touch it does not stop the run
    prices[1].loc[:, "CDI"] = np.nan
    C.run_account(prices, W, cl.index[0], cfg=cfg)


def test_the_account_with_the_whole_balance_in_a_bucket_is_the_index_with_the_contributions():
    cl, op, funds, ptax, br = frames(300)
    prices = C.account_prices(cl, op, funds, ptax, br)
    W = pd.DataFrame(0.0, cl.index, C.SLEEVE)
    cfg = {c.key: c for c in C.configs()}["C|IMA-B 5|1.0"]
    res = C.run_account(prices, W, cl.index[0], cfg=cfg, cost=0.0, tax_rate=0.0)
    assert C.direct_index_account(res.net.flows, br["IMA-B 5"], 10_000.0) == pytest.approx(res.net.equity.iloc[-1], rel=1e-9)


def test_excess_curve_compounds_the_unit_return_less_the_cdi_return():
    i = idx(4)
    unit = pd.Series([1.0, 1.02, 1.02 * 1.01, 1.02 * 1.01 * 0.99], i)
    cdi = pd.Series([0.0, 0.01, 0.01, 0.0], i)
    out = C.excess_curve(unit, cdi)
    assert out.tolist() == pytest.approx([1.0, 1.0 + 0.0 + 0.02 - 0.01, (1.01) * (1 + 0.01 - 0.01), 1.01 * (1 - 0.01)])


def test_crash_returns_read_the_curve_inside_each_window_and_say_nan_outside_the_run():
    i = pd.bdate_range("2019-06-03", "2021-01-01")
    unit = pd.Series(np.linspace(1, 2, len(i)), i)
    out = C.crash_returns(unit)
    a, b = C.CRASHES["covid"]
    assert out["covid"] == pytest.approx(unit.loc[:b].iloc[-1] / unit.loc[a:].iloc[0] - 1, rel=1e-9) and np.isnan(out["2008"]) and np.isnan(out["2025"])


# ---- the verdicts at the edge of each bar ------------------------------------------------------------

BONDS = C.META["configs"]["F_fixed_income_choice"]["bond"]
F_TABLE = {("IMA-B 5", 0.2): (.258, -.23), ("IMA-B 5", 0.4): (.24, -.18), ("IMA-B", 0.2): (.258, -.23), ("IMA-B", 0.4): (.239, -.19), ("CDI", 0.2): (.255, -.25),
           ("CDI", 0.4): (.233, -.19), ("IEF", 0.2): (.252, -.25), ("IEF", 0.4): (.225, -.28), ("ZROZ", 0.2): (.253, -.26), ("ZROZ", 0.4): (.226, -.32)}


def table(**patch):
    """The 28 rows the verdicts read, every hypothesis passing with room; `patch` replaces rows by (key, lens) written as 'key@lens' with an (irr, max_dd) pair."""
    t = {("S|0.0", "brl"): (.213, -.28), ("S|0.0", "usd"): (.158, -.47), ("S|0.3", "brl"): (.277, -.29), ("S|0.3", "usd"): (.22, -.32)}
    t |= {(f"F|{b}|{c}", "brl"): v for (b, c), v in F_TABLE.items()}
    t |= {(f"C|IMA-B 5|{k / 10:.1f}", "brl"): (.277 - .016 * k, -.29 + .03 * k) for k in range(1, 6)}
    for k, v in patch.items():
        key, lens = k.split("@")
        t[key, lens] = v
    return [{"key": key, "lens": lens, "irr": irr, "max_dd": dd} for (key, lens), (irr, dd) in t.items()]


def verdict(h, gates=4, **patch):
    return C.verdicts(table(**patch), gates)[h]


def test_every_hypothesis_passes_on_the_reference_table_and_lists_what_it_measured():
    v = C.verdicts(table(), 4)
    assert {h: x["pass"] for h, x in v.items()} == {f"H{i}": True for i in range(1, 7)}
    assert v["H1"]["measured"]["core_gap"] == pytest.approx(0.19) and v["H5"]["measured"]["cost_per_10pp"] == pytest.approx(0.016)


def test_h1_core_gap_at_least_ten_points_and_base_gap_positive():
    assert verdict("H1", **{"S|0.0@usd": (.158, -.38)})["pass"] and not verdict("H1", **{"S|0.0@usd": (.158, -.3799)})["pass"]
    assert not verdict("H1", **{"S|0.3@usd": (.22, -.29)})["pass"] and not verdict("H1", **{"S|0.3@usd": (.22, -.28)})["pass"] and verdict("H1", **{"S|0.3@usd": (.22, -.2901)})["pass"]


def test_h2_irr_gain_and_a_drawdown_that_does_not_move():
    assert verdict("H2", **{"S|0.3@brl": (.243, -.31)})["pass"] and not verdict("H2", **{"S|0.3@brl": (.2429, -.28)})["pass"]
    assert not verdict("H2", **{"S|0.3@brl": (.277, -.3101)})["pass"] and not verdict("H2", **{"S|0.3@brl": (.277, -.2499)})["pass"]
    assert verdict("H2", **{"S|0.3@brl": (.277, -.25)})["pass"] and verdict("H2", **{"S|0.3@brl": (.277, -.31)})["pass"]


def test_h3_ima_b_5_within_the_tolerances_of_the_best_return_and_the_shallowest_drawdown():
    assert verdict("H3", **{"F|IMA-B 5|0.4@brl": (.236, -.18)})["pass"] and not verdict("H3", **{"F|IMA-B 5|0.4@brl": (.2359, -.18)})["pass"]
    assert verdict("H3", **{"F|IMA-B 5|0.2@brl": (.258, -.24)})["pass"] and not verdict("H3", **{"F|IMA-B 5|0.2@brl": (.258, -.2401)})["pass"]


def test_h4_treasuries_deeper_lower_and_deeper_with_more_bucket():
    shallow = {"F|IEF|0.2@brl": (.252, -.20)}                                           # IEF's 20% account shallower than the edge cases below, so (c) holds
    assert verdict("H4", **shallow, **{"F|IEF|0.4@brl": (.225, -.23)})["pass"] and not verdict("H4", **shallow, **{"F|IEF|0.4@brl": (.225, -.2299)})["pass"]
    assert verdict("H4", **{"F|ZROZ|0.4@brl": (.235, -.32)})["pass"] and not verdict("H4", **{"F|ZROZ|0.4@brl": (.2351, -.32)})["pass"]
    assert not verdict("H4", **{"F|IEF|0.2@brl": (.252, -.30)})["pass"]                # deeper at 20% than at 40%
    assert not verdict("H4", **{"F|ZROZ|0.2@brl": (.253, -.32)})["pass"]               # equal is not deeper


def test_h5_the_price_of_each_ten_points_of_ima_b_5():
    cost = lambda step: {f"C|IMA-B 5|{k / 10:.1f}@brl": (.277 - step * k, -.29 + .03 * k) for k in range(1, 6)}  # noqa: E731
    assert verdict("H5", **cost(.010))["pass"] and verdict("H5", **cost(.025))["pass"]
    assert not verdict("H5", **cost(.0099))["pass"] and not verdict("H5", **cost(.0251))["pass"]
    dd = lambda step: {f"C|IMA-B 5|{k / 10:.1f}@brl": (.277 - .016 * k, -.29 + step * k) for k in range(1, 6)}  # noqa: E731
    assert verdict("H5", **dd(.02))["pass"] and not verdict("H5", **dd(.0199))["pass"]
    assert not verdict("H5", **{"C|IMA-B 5|0.3@brl": (.277 - .016 * 2, -.29 + .03 * 3)})["pass"]            # the return does not fall at the third step
    assert not verdict("H5", **{"C|IMA-B 5|0.4@brl": (.277 - .016 * 4, -.29 + .03 * 3)})["pass"]            # the drawdown does not get shallower at the fourth


def test_h6_fewer_than_five_gates():
    assert verdict("H6", 4)["pass"] and not verdict("H6", 5)["pass"] and verdict("H6", 0) == {"pass": True, "measured": {"passed_required": 0}}


def test_a_missing_row_says_which():
    rows = [r for r in table() if not (r["key"] == "S|0.0" and r["lens"] == "brl")]
    with pytest.raises(KeyError, match=re.escape("expected one row for 'S|0.0' in the 'brl' lens, found 0")):
        C.verdicts(rows, 0)
